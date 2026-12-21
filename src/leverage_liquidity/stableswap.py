"""Two-coin stableswap invariant in scaled balances and its loss-versus-rebalancing coefficient.

Invariant with ``alpha = A n**n = 4A`` (``n = 2``)::

    alpha (x0 + x1) + D = alpha D + D**3 / (4 x0 x1)

``x0`` is the stablecoin balance and ``x1`` the asset balance multiplied by the pool's scale.
"""

from __future__ import annotations

from math import sqrt

__all__ = ["ss_D", "ss_x0_given_x1", "ss_price", "ss_state_at_price",
           "centre_lvr_coefficient", "lvr_coefficient", "risky_weight"]


def ss_D(x0: float, x1: float, alpha: float) -> float:
    """Solve the invariant for ``D`` by Newton iteration."""
    S = x0 + x1
    D = S
    for _ in range(255):
        Dp = D * D * D / (4 * x0 * x1)
        Dn = (alpha * S + 2 * Dp) * D / ((alpha - 1) * D + 3 * Dp)
        if abs(Dn - D) <= 1e-15 * D:
            return Dn
        D = Dn
    return D


def ss_x0_given_x1(x1: float, D: float, alpha: float) -> float:
    """``x0`` on the curve: root of ``alpha x0**2 + x0 (alpha x1 + D - alpha D) - D**3/(4 x1)``."""
    b = alpha * x1 + D - alpha * D
    c = D ** 3 / (4 * x1)
    return (-b + sqrt(b * b + 4 * alpha * c)) / (2 * alpha)


def ss_price(x0: float, x1: float, D: float, alpha: float) -> float:
    """Marginal price of the scaled asset in stablecoin, ``-dx0/dx1``."""
    q = D ** 3 / (4 * x0 * x1)
    return x0 * (alpha * x1 + q) / (x1 * (alpha * x0 + q))


def ss_state_at_price(pi: float, D: float, alpha: float) -> tuple[float, float]:
    """Balances ``(x0, x1)`` on the curve with marginal price ``pi`` (bisection on ``x1``)."""
    lo, hi = 1e-12 * D, 1e6 * D
    for _ in range(200):
        mid = sqrt(lo * hi)
        if ss_price(ss_x0_given_x1(mid, D, alpha), mid, D, alpha) > pi:
            lo = mid
        else:
            hi = mid
    x1 = sqrt(lo * hi)
    return ss_x0_given_x1(x1, D, alpha), x1


def centre_lvr_coefficient(A: float) -> float:
    """Proposition 1.4: at the centre of the two-coin stableswap curve the
    loss-versus-rebalancing coefficient is ``(1 + 2A) / 8``."""
    return (1 + 2 * A) / 8


def risky_weight(pi: float, alpha: float, D: float = 2.0) -> float:
    """Share of pool value held in the asset at marginal price ``pi``."""
    x0, x1 = ss_state_at_price(pi, D, alpha)
    return pi * x1 / (x0 + pi * x1)


def lvr_coefficient(pi: float, alpha: float, h: float = 1e-5, D: float = 2.0) -> float:
    """Numerical ``p**2 |x1'(p)| / (2 V)`` at marginal price ``pi`` by central difference."""
    x0, x1 = ss_state_at_price(pi, D, alpha)
    up = ss_state_at_price(pi * (1 + h), D, alpha)[1]
    dn = ss_state_at_price(pi * (1 - h), D, alpha)[1]
    slope = abs(up - dn) / (2 * h * pi)
    return pi * pi * slope / (2 * (x0 + pi * x1))
