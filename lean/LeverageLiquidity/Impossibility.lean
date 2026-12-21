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
# Accounting identity and the tracking impossibility (discrete form)

A mechanism holds cash `c` and `h` units of an asset. It trades `a` units (positive: it buys) at
price `q` while the reference price is `p`; the counterparty's mark-to-market profit is
`a (q - p)`. The reference price then moves to `p'`.
-/

open Finset

namespace LeverageLiquidity

/-- One trade followed by one price move: wealth at reference prices changes by the gain on the
new holding minus the counterparty's profit. -/
theorem trade_accounting (c h a q p p' : ℝ) :
    (c - a * q) + (h + a) * p' = (c + h * p) + (h + a) * (p' - p) - a * (q - p) := by ring

/-- `n` steps: wealth is initial wealth plus the gains of the holdings minus all counterparty
profits plus external inflow `s` (fees paid by other traders, subsidy). -/
theorem path_accounting (W g prof s : ℕ → ℝ)
    (hstep : ∀ i, W (i + 1) = W i + g i - prof i + s i) (n : ℕ) :
    W n = W 0 + ∑ i ∈ range n, g i - ∑ i ∈ range n, prof i + ∑ i ∈ range n, s i := by
  induction n with
  | zero => simp
  | succ m ih =>
    rw [sum_range_succ, sum_range_succ, sum_range_succ, hstep m, ih]
    ring

/-- Minimal subsidy. If the mechanism ends at least level with the gains of its own holdings (in
particular if it tracks a benchmark whose holdings it shares), external inflow is at least the
total profit of its counterparties. -/
theorem subsidy_lower_bound (W g prof s : ℕ → ℝ)
    (hstep : ∀ i, W (i + 1) = W i + g i - prof i + s i) (n : ℕ)
    (htrack : W 0 + ∑ i ∈ range n, g i ≤ W n) :
    ∑ i ∈ range n, prof i ≤ ∑ i ∈ range n, s i := by
  have h := path_accounting W g prof s hstep n
  linarith

/-- One-step impossibility. The mechanism holds `h` before a move that can be `+u` or `-v`, the
target exposure is `N`, and there is no external inflow. If on each branch the excess over the
target, `(h - N) Δp`, equals a non-negative counterparty profit, then `h = N` and both profits are
zero. -/
theorem one_step_no_tracking (h N u v pu pd : ℝ) (hu : 0 < u) (hv : 0 < v)
    (hup : (h - N) * u = pu) (hdn : (h - N) * (-v) = pd) (h1 : 0 ≤ pu) (h2 : 0 ≤ pd) :
    h = N ∧ pu = 0 ∧ pd = 0 := by
  have ha : 0 ≤ h - N := by
    by_contra hc
    push Not at hc
    nlinarith
  have hb : h - N ≤ 0 := by
    by_contra hc
    push Not at hc
    nlinarith
  have he : h - N = 0 := le_antisymm hb ha
  refine ⟨by linarith, ?_, ?_⟩
  · rw [← hup, he]; ring
  · rw [← hdn, he]; ring

end LeverageLiquidity
