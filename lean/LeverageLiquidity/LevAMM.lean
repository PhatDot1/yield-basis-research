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
# The releverage AMM (equations 13-23 of the paper)

State: collateral `y`, debt `d`, oracle price `po`, leverage `L`; `c = po * y`.
`k = (L / (2L - 1))^2`; `x0` is the larger root of `k x0^2 - c x0 + c d = 0` (equations 19, 20).
Square roots are carried as witnesses: `q` with `0 ≤ q` and `q ^ 2 =` the radicand.
-/

namespace LeverageLiquidity

noncomputable section

/-- `(L / (2L - 1))^2`. -/
def kL (L : ℝ) : ℝ := (L / (2 * L - 1)) ^ 2

/-- Discriminant of equation (19), with `c = po * y`. -/
def disc (L c d : ℝ) : ℝ := c ^ 2 - 4 * c * kL L * d

/-- Equation (20): the larger root, given a square root `q` of the discriminant. -/
def x0 (L c q : ℝ) : ℝ := (c + q) / (2 * kL L)

theorem kL_pos (L : ℝ) (hL : 1 / 2 < L) : 0 < kL L := by
  unfold kL
  have h1 : 0 < 2 * L - 1 := by linarith
  have h2 : 0 < L := by linarith
  positivity

/-- Equation (19) holds at `x0`. -/
theorem x0_root (L c d q : ℝ) (hL : 1 / 2 < L) (hq : q ^ 2 = disc L c d) :
    kL L * x0 L c q ^ 2 - c * x0 L c q + c * d = 0 := by
  have hk := kL_pos L hL
  have hk' : kL L ≠ 0 := ne_of_gt hk
  unfold x0
  unfold disc at hq
  field_simp
  nlinarith [hq]

/-- Equation (16): at the ideal debt `d = (L - 1) / L * c` the discriminant is the square of
`c / (2L - 1)` and the root is `(2L - 1) / L * c`. -/
theorem disc_equilibrium (L c : ℝ) (hL : 1 / 2 < L) :
    disc L c ((L - 1) / L * c) = (c / (2 * L - 1)) ^ 2 := by
  have h1 : (2 * L - 1) ≠ 0 := by linarith
  have h2 : L ≠ 0 := by linarith
  have h3 : (2 * L - 1) ^ 2 ≠ 0 := pow_ne_zero 2 h1
  unfold disc kL
  have e1 : (L / (2 * L - 1)) ^ 2 * ((L - 1) / L * c) = L * (L - 1) * c / (2 * L - 1) ^ 2 := by
    have hL2 : L * 2 - 1 ≠ 0 := by
      intro h; apply h1; linarith
    rw [div_pow, eq_div_iff h3]
    field_simp
  have e2 : (c / (2 * L - 1)) ^ 2 = c ^ 2 / (2 * L - 1) ^ 2 := div_pow c _ 2
  have e3 : c ^ 2 - 4 * c * (L / (2 * L - 1)) ^ 2 * ((L - 1) / L * c)
      = c ^ 2 - 4 * c * ((L / (2 * L - 1)) ^ 2 * ((L - 1) / L * c)) := by ring
  rw [e3, e1, e2, eq_div_iff h3]
  have e4 : (c ^ 2 - 4 * c * (L * (L - 1) * c / (2 * L - 1) ^ 2)) * (2 * L - 1) ^ 2
      = c ^ 2 * (2 * L - 1) ^ 2 - 4 * c * (L * (L - 1) * c) * ((2 * L - 1) ^ 2 / (2 * L - 1) ^ 2) := by
    ring
  rw [e4, div_self h3]
  ring

theorem x0_equilibrium (L c : ℝ) (hL : 1 / 2 < L) :
    x0 L c (c / (2 * L - 1)) = (2 * L - 1) / L * c := by
  have h1 : (2 * L - 1) ≠ 0 := by linarith
  have h2 : L ≠ 0 := by linarith
  unfold x0 kL
  field_simp
  ring

/-- At equilibrium the virtual reserve `x0 - d` equals `c = po * y`: the AMM price equals the
oracle (equation 15). -/
theorem price_equilibrium (L c : ℝ) (hL : 1 / 2 < L) :
    x0 L c (c / (2 * L - 1)) - (L - 1) / L * c = c := by
  rw [x0_equilibrium L c hL]
  have h2 : L ≠ 0 := by linarith
  field_simp
  ring

/-- Leverage two: the root exists exactly when the debt is at most nine sixteenths of the
collateral value. -/
theorem disc_nonneg_iff_two (c d : ℝ) (hc : 0 < c) : 0 ≤ disc 2 c d ↔ d ≤ 9 / 16 * c := by
  unfold disc kL
  constructor
  · intro h
    by_contra hcon
    push Not at hcon
    nlinarith
  · intro h
    nlinarith

/-- Equations (21) and (23) agree. For a non-negative root `X` of equation (19), the invariant
times the oracle price, `(X - d) c`, is the square of `L / (2L - 1) X`; hence with `g` its
non-negative square root, the equity after zero-fee arbitrage to the oracle price, `2 g - X`,
equals `X / (2L - 1)`. -/
theorem value_eq (L c d X g : ℝ) (hL : 1 / 2 < L) (hX : 0 ≤ X)
    (hroot : kL L * X ^ 2 - c * X + c * d = 0) (hg0 : 0 ≤ g) (hg : g ^ 2 = (X - d) * c) :
    2 * g - X = X / (2 * L - 1) := by
  have h1 : 0 < 2 * L - 1 := by linarith
  have h2 : 0 < L := by linarith
  have e : (X - d) * c = (L / (2 * L - 1) * X) ^ 2 := by
    unfold kL at hroot
    nlinarith [hroot]
  have hnn : 0 ≤ L / (2 * L - 1) * X := mul_nonneg (le_of_lt (div_pos h2 h1)) hX
  have hgeq : g = L / (2 * L - 1) * X := by
    have h3 : g ^ 2 = (L / (2 * L - 1) * X) ^ 2 := by rw [hg, e]
    nlinarith [sq_nonneg (g - L / (2 * L - 1) * X), sq_nonneg (g + L / (2 * L - 1) * X)]
  rw [hgeq]
  field_simp
  ring

/-- Zero-fee arbitrage loss on the curve `x y = const` with virtual reserve `x = x0 - d`.
Mark-to-market equity is `P y - d` before and `2 √(x y P) - x - d` after; the difference is
`(√(P y) - √x)^2`. Witnesses: `a = √(P y)`, `b = √x`, so `a b = √(x y P)`. -/
theorem arb_loss (x y P d a b : ℝ) (ha : a ^ 2 = P * y) (hb : b ^ 2 = x) :
    (P * y - d) - (2 * (a * b) - x - d) = (a - b) ^ 2 := by
  rw [← ha, ← hb]; ring

/-- Hence arbitrage never raises equity. -/
theorem arb_loss_nonneg (x y P d a b : ℝ) (ha : a ^ 2 = P * y) (hb : b ^ 2 = x) :
    2 * (a * b) - x - d ≤ P * y - d := by
  have h := arb_loss x y P d a b ha hb
  nlinarith [sq_nonneg (a - b)]

/-- Dead zone, sell side. Fee `f` on output. If the AMM price net of fee does not exceed the
market price `P`, no sale of collateral to the AMM is profitable at `P`. -/
theorem no_profit_sell (x y P f dy : ℝ) (hx : 0 < x) (hy : 0 < y) (hf1 : f ≤ 1)
    (hdy : 0 < dy) (hband : x / y * (1 - f) ≤ P) :
    (1 - f) * (x - x * y / (y + dy)) ≤ P * dy := by
  have hyd : 0 < y + dy := by linarith
  have e : x - x * y / (y + dy) = x * dy / (y + dy) := by
    field_simp
    ring
  rw [e]
  have h1 : x * dy / (y + dy) ≤ x / y * dy := by
    rw [div_le_iff₀ hyd]
    have e3 : x / y * dy * (y + dy) = x * dy + x / y * dy * dy := by
      field_simp
    rw [e3]
    have : 0 ≤ x / y * dy * dy := by positivity
    linarith
  have h1f : 0 ≤ 1 - f := by linarith
  calc (1 - f) * (x * dy / (y + dy)) ≤ (1 - f) * (x / y * dy) :=
        mul_le_mul_of_nonneg_left h1 h1f
    _ = x / y * (1 - f) * dy := by ring
    _ ≤ P * dy := mul_le_mul_of_nonneg_right hband (le_of_lt hdy)

/-- Dead zone, buy side. If the market price net of fee does not exceed the AMM price, no
purchase of collateral from the AMM is profitable at `P`. -/
theorem no_profit_buy (x y P f dx : ℝ) (hx : 0 < x) (hy : 0 < y) (hP : 0 ≤ P)
    (hf1 : f ≤ 1) (hdx : 0 < dx) (hband : P * (1 - f) ≤ x / y) :
    P * ((1 - f) * (y - x * y / (x + dx))) ≤ dx := by
  have hxd : 0 < x + dx := by linarith
  have e : y - x * y / (x + dx) = y * dx / (x + dx) := by
    field_simp
    ring
  rw [e]
  have h1 : y * dx / (x + dx) ≤ y / x * dx := by
    rw [div_le_iff₀ hxd]
    have e3 : y / x * dx * (x + dx) = y * dx + y / x * dx * dx := by
      field_simp
    rw [e3]
    have : 0 ≤ y / x * dx * dx := by positivity
    linarith
  have hb : P * (1 - f) * (y / x) ≤ 1 := by
    have h5 : P * (1 - f) * (y / x) ≤ x / y * (y / x) :=
      mul_le_mul_of_nonneg_right hband (by positivity)
    have e2 : x / y * (y / x) = 1 := by field_simp
    linarith
  have h1f : 0 ≤ 1 - f := by linarith
  calc P * ((1 - f) * (y * dx / (x + dx))) ≤ P * ((1 - f) * (y / x * dx)) :=
        mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_left h1 h1f) hP
    _ = P * (1 - f) * (y / x) * dx := by ring
    _ ≤ 1 * dx := mul_le_mul_of_nonneg_right hb (le_of_lt hdx)
    _ = dx := one_mul dx

/-- Optimal sell-leg profit per unit of collateral value, as a square: `a = √π` (AMM price over
market price), `b = √(1 - f)`. -/
theorem sell_leg_form (a b : ℝ) : b ^ 2 * a ^ 2 - 2 * (a * b) + 1 = (a * b - 1) ^ 2 := by ring

/-- Optimal buy-leg profit per unit of collateral value, as a square. -/
theorem buy_leg_form (a b : ℝ) : b ^ 2 - 2 * (a * b) + a ^ 2 = (b - a) ^ 2 := by ring

/-- Leverage two, exact oracle step from equilibrium with collateral price ratio `ρ`. The new
normalised root `X = x0' / (P y)` solves `(4/9) X^2 - ρ X + ρ / 2 = 0`. The post-arbitrage equity
ratio is `2 X / 3` and the mark-to-market ratio is `2 ρ - 1`; their gap times `2 X - 1` equals
`(2 X - 3)^2 / 9`. -/
theorem step_gap_two (ρ X : ℝ) (hroot : 4 / 9 * X ^ 2 - ρ * X + ρ / 2 = 0) :
    (2 * ρ - 1 - 2 * X / 3) * (2 * X - 1) = (2 * X - 3) ^ 2 / 9 := by
  have hρ : ρ * (2 * X - 1) = 8 / 9 * X ^ 2 := by linarith
  have : (2 * ρ - 1 - 2 * X / 3) * (2 * X - 1)
      = 2 * (ρ * (2 * X - 1)) - (1 + 2 * X / 3) * (2 * X - 1) := by ring
  rw [this, hρ]; ring

/-- Consequently the post-arbitrage equity is below mark-to-market whenever `X > 1/2`
(the virtual reserve `x0 - d` is positive). -/
theorem step_loss_nonneg_two (ρ X : ℝ) (hX : 1 / 2 < X)
    (hroot : 4 / 9 * X ^ 2 - ρ * X + ρ / 2 = 0) : 2 * X / 3 ≤ 2 * ρ - 1 := by
  have h := step_gap_two ρ X hroot
  have hpos : 0 < 2 * X - 1 := by linarith
  by_contra hc
  push Not at hc
  have : (2 * ρ - 1 - 2 * X / 3) * (2 * X - 1) < 0 := by
    apply mul_neg_of_neg_of_pos <;> linarith
  nlinarith [sq_nonneg (2 * X - 3)]

end

end LeverageLiquidity
