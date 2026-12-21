import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.ByContra
import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Algebra.BigOperators.Group.Finset.Basic

/-!
# Constant-leverage liquidity position: discrete identities

`r` is the gross return of the asset over one releverage interval. A zero-fee constant-product LP
token has gross return `s = √r`; square roots are carried as witnesses (`0 ≤ s`, `s ^ 2 = r`).
A position releveraged to leverage `2` at the start of the interval has gross return `2 s - 1`.
-/

open Finset

namespace LeverageLiquidity

/-- Exact shortfall of one step against the asset. -/
theorem step_shortfall (r s : ℝ) (hs : s ^ 2 = r) : r - (2 * s - 1) = (s - 1) ^ 2 := by
  rw [← hs]; ring

/-- The leveraged position never beats the asset over a step. -/
theorem step_le (r s : ℝ) (hs : s ^ 2 = r) : 2 * s - 1 ≤ r := by
  have h := step_shortfall r s hs
  nlinarith [sq_nonneg (s - 1)]

/-- Equality holds only if the price did not move. -/
theorem step_eq_iff (r s : ℝ) (hs : s ^ 2 = r) : 2 * s - 1 = r ↔ s = 1 := by
  constructor
  · intro h
    have h2 := step_shortfall r s hs
    have h3 : (s - 1) ^ 2 = 0 := by linarith
    have h4 : s - 1 = 0 := by
      by_contra hne
      have : 0 < (s - 1) ^ 2 := by positivity
      linarith
    linarith
  · intro h
    subst h
    rw [← hs]; norm_num

/-- The position is wiped out by one step exactly when the asset loses three quarters. -/
theorem wipeout_iff (r s : ℝ) (h0 : 0 ≤ s) (hs : s ^ 2 = r) : 2 * s - 1 ≤ 0 ↔ r ≤ 1 / 4 := by
  constructor
  · intro h1
    nlinarith
  · intro h1
    by_contra hc
    push Not at hc
    nlinarith

/-- Leverage `L` (a natural number) on collateral with gross return `ρ ≥ 0`: the releveraged
position's gross return `L ρ - (L - 1)` is at most `ρ ^ L` (Bernoulli). With `ρ ^ L = r` the right
side is the asset's return. -/
theorem leverage_le_pow (L : ℕ) (ρ : ℝ) (hρ : 0 ≤ ρ) : (L : ℝ) * ρ - ((L : ℝ) - 1) ≤ ρ ^ L := by
  induction L with
  | zero => simp
  | succ n ih =>
    rw [pow_succ]
    push_cast
    by_cases hn : n = 0
    · subst hn; simp
    · have hn1 : (1 : ℝ) ≤ n := by exact_mod_cast Nat.one_le_iff_ne_zero.mpr hn
      have h1 : ((n : ℝ) * ρ - ((n : ℝ) - 1)) * ρ ≤ ρ ^ n * ρ := mul_le_mul_of_nonneg_right ih hρ
      nlinarith [sq_nonneg (ρ - 1), mul_nonneg (by linarith : (0 : ℝ) ≤ (n : ℝ)) (sq_nonneg (ρ - 1))]

/-- Along a path of `n` releverage intervals with no wipe-out (`s i ≥ 1/2`), the position's
cumulative gross return is at most the asset's. -/
theorem path_le (n : ℕ) (r s : ℕ → ℝ) (hs : ∀ i, s i ^ 2 = r i) (hhalf : ∀ i, 1 / 2 ≤ s i) :
    ∏ i ∈ range n, (2 * s i - 1) ≤ ∏ i ∈ range n, r i := by
  induction n with
  | zero => simp
  | succ m ih =>
    rw [prod_range_succ, prod_range_succ]
    have hnn : 0 ≤ ∏ i ∈ range m, (2 * s i - 1) :=
      prod_nonneg (fun i _ => by linarith [hhalf i])
    have h0 : 0 ≤ r m := by rw [← hs m]; positivity
    exact mul_le_mul ih (step_le (r m) (s m) (hs m)) (by linarith [hhalf m])
      (le_trans hnn ih)

/-- If leverage times the pool's risky weight is one, the rebalancing portfolio of the leveraged
position holds the asset for the whole equity and no cash. -/
theorem rebalancing_is_hold (L w V : ℝ) (h : L * w = 1) :
    L * w * V = V ∧ (1 - w) * L * V - (L - 1) * V = 0 := by
  constructor
  · rw [h]; ring
  · have : (1 - w) * L * V - (L - 1) * V = (1 - L * w) * V := by ring
    rw [this, h]; ring

/-- Coefficient of quadratic variation in `d log V` (Theorem 1): it reduces to `- L ℓ` when
`L w = 1`. -/
theorem drift_coeff (L w ell : ℝ) (h : L * w = 1) :
    L * w / 2 - L * ell - L ^ 2 * w ^ 2 / 2 = -(L * ell) := by
  have h2 : L ^ 2 * w ^ 2 = 1 := by
    have : L ^ 2 * w ^ 2 = (L * w) ^ 2 := by ring
    rw [this, h]; norm_num
  rw [h, h2]; ring

/-- Constant product, leverage two: the drag coefficient is one quarter. -/
theorem xyk_drag :
    (2 : ℝ) * (1 / 2) / 2 - 2 * (1 / 8) - 2 ^ 2 * (1 / 2 : ℝ) ^ 2 / 2 = -(1 / 4) := by
  norm_num

/-- Weighted geometric-mean pool with weight `w` (loss-versus-rebalancing coefficient
`w (1 - w) / 2`): with `L w = 1` the drag coefficient of the leveraged position is `(1 - w) / 2`. -/
theorem g3m_drag (L w : ℝ) (h : L * w = 1) : L * (w * (1 - w) / 2) = (1 - w) / 2 := by
  have : L * (w * (1 - w) / 2) = (L * w) * (1 - w) / 2 := by ring
  rw [this, h]; ring

end LeverageLiquidity
