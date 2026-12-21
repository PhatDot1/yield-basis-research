import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity

/-!
# Two-coin stableswap at its centre

Invariant in scaled balances, with `α = 4A`:
`F(x, y) = α (x + y) + D - α D - D^3 / (4 x y) = 0`.

The first and second partial derivatives of `F` are entered below as definitions. The theorems
check the algebra of the implicit differentiation at the centre `x = y = D / 2`: the curve passes
through the centre, the marginal price there is one, a tangent displacement `(u, -u)` changes the
price `F_x / F_y` at the rate `-8 / (D (α + 2))` per unit of `u`, and the resulting
loss-versus-rebalancing coefficient `p^2 |dx/dp| / (2 V)` is `(1 + 2A) / 8`. That the definitions
are the partial derivatives of `F` is not checked here.
-/

namespace LeverageLiquidity

noncomputable section

/-- Left side minus right side of the invariant. -/
def ssF (α D x y : ℝ) : ℝ := α * (x + y) + D - α * D - D ^ 3 / (4 * x * y)

/-- `∂F/∂x`. -/
def ssFx (α D x y : ℝ) : ℝ := α + D ^ 3 / (4 * x ^ 2 * y)

/-- `∂F/∂y`. -/
def ssFy (α D x y : ℝ) : ℝ := α + D ^ 3 / (4 * x * y ^ 2)

/-- `∂²F/∂x²`. -/
def ssFxx (D x y : ℝ) : ℝ := -(D ^ 3 / (2 * x ^ 3 * y))

/-- `∂²F/∂x∂y`. -/
def ssFxy (D x y : ℝ) : ℝ := -(D ^ 3 / (4 * x ^ 2 * y ^ 2))

/-- `∂²F/∂y²`. -/
def ssFyy (D x y : ℝ) : ℝ := -(D ^ 3 / (2 * x * y ^ 3))

/-- The balanced state lies on the curve. -/
theorem ss_centre_on_curve (α D : ℝ) (hD : 0 < D) : ssF α D (D / 2) (D / 2) = 0 := by
  have h : D ≠ 0 := ne_of_gt hD
  unfold ssF
  field_simp
  ring

/-- Both first derivatives equal `α + 2` at the centre, so the marginal price is one and the
tangent direction is `(u, -u)`. -/
theorem ss_centre_gradient (α D : ℝ) (hD : 0 < D) :
    ssFx α D (D / 2) (D / 2) = α + 2 ∧ ssFy α D (D / 2) (D / 2) = α + 2 := by
  have h : D ≠ 0 := ne_of_gt hD
  unfold ssFx ssFy
  constructor <;> (field_simp; ring)

/-- First-order change of the price `F_x / F_y` along the tangent displacement `(u, -u)` at the
centre: `-8 u / (D (α + 2))`. -/
theorem ss_centre_price_slope (α D u : ℝ) (hD : 0 < D) (hα : 0 ≤ α) :
    ((ssFxx D (D / 2) (D / 2) * u + ssFxy D (D / 2) (D / 2) * (-u)) * ssFy α D (D / 2) (D / 2)
        - ssFx α D (D / 2) (D / 2) * (ssFxy D (D / 2) (D / 2) * u + ssFyy D (D / 2) (D / 2) * (-u)))
      / ssFy α D (D / 2) (D / 2) ^ 2
      = -(8 * u) / (D * (α + 2)) := by
  have h : D ≠ 0 := ne_of_gt hD
  have h2 : α + 2 ≠ 0 := by linarith
  obtain ⟨hx, hy⟩ := ss_centre_gradient α D hD
  rw [hx, hy]
  unfold ssFxx ssFxy ssFyy
  field_simp
  ring

/-- Loss-versus-rebalancing coefficient at the centre. With price `1`, pool value `D` and depth
`|dx/dp| = D (α + 2) / 8` (the reciprocal of the slope above), `p^2 |dx/dp| / (2 V)` equals
`(1 + 2A) / 8` for `α = 4A`. -/
theorem ss_centre_lvr (A D : ℝ) (hD : 0 < D) :
    (1 : ℝ) ^ 2 * (D * (4 * A + 2) / 8) / (2 * D) = (1 + 2 * A) / 8 := by
  have h : D ≠ 0 := ne_of_gt hD
  field_simp
  ring

end

end LeverageLiquidity
