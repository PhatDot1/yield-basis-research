"""The releverage AMM of Egorov (2025), equations (13)-(23), and its closed forms.

State: collateral ``y`` (pool tokens), debt ``d`` (stablecoin), oracle price ``p_o`` of one
pool token, leverage ``L``. With ``k = (L / (2L - 1))**2``:

* ``x0`` is the larger root of ``k x0**2 - p_o y x0 + p_o y d = 0``      (eqs. 19, 20);
* at fixed ``p_o`` trades preserve ``(x0 - d) y``                         (eq. 14);
* the value at the oracle price is ``x0 / (2L - 1)``                      (eq. 21).

The fee is taken on the output amount and stays in the AMM, as in the deployed contract's
``exchange``. Everything is plain floating point.
"""

from __future__ import annotations

from math import sqrt

__all__ = [
    "LevAMM", "kappa", "solvability_bound", "x0_norm", "price_ratio", "step_ratio",
    "exact_oracle_step_ratio", "second_order_loss", "price_response",
]


def kappa(L: float) -> float:
    """``k = (L / (2L - 1))**2``."""
    return (L / (2 * L - 1)) ** 2


def solvability_bound(L: float) -> float:
    """Smallest oracle ratio ``omega`` for which eq. (20) has a real root from equilibrium:
    ``4 L (L - 1) / (2L - 1)**2`` (8/9 for ``L = 2``)."""
    return 4 * L * (L - 1) / (2 * L - 1) ** 2


class LevAMM:
    """Releverage AMM holding ``y`` pool tokens against debt ``d``."""

    def __init__(self, y: float, p_o: float, L: float = 2.0, fee: float = 0.0,
                 d: float | None = None):
        self.y = y
        self.L = L
        self.k = kappa(L)
        self.fee = fee
        self.p_o = p_o
        self.d = y * p_o * (L - 1) / L if d is None else d

    def x0(self) -> float:
        cv = self.p_o * self.y
        disc = cv * cv - 4 * cv * self.k * self.d
        if disc < 0:
            raise ValueError("eq. (20) has no real root")
        return (cv + sqrt(disc)) / (2 * self.k)

    def price(self) -> float:
        """Marginal price of the pool token quoted by the AMM, ``(x0 - d) / y``."""
        return (self.x0() - self.d) / self.y

    def value_formula(self) -> float:
        """Eq. (21): ``x0 / (2L - 1)``."""
        return self.x0() / (2 * self.L - 1)

    def equity(self, P: float) -> float:
        """Mark-to-market equity at pool-token price ``P``."""
        return P * self.y - self.d

    def arb(self, P: float) -> float:
        """An arbitrageur trades until the marginal price net of the fee equals the market
        price ``P``; no trade inside the band. Returns the arbitrageur's profit at ``P``."""
        x = self.x0() - self.d
        y = self.y
        inv = x * y
        p_amm = x / y
        f = self.fee
        if P * (1 - f) > p_amm:            # buys pool tokens from the AMM
            pt = P * (1 - f)
            x_new = sqrt(inv * pt)
            dx_in = x_new - x
            dy_out = (y - x_new / pt) * (1 - f)
            self.d -= dx_in
            self.y -= dy_out
            return dy_out * P - dx_in
        if P < p_amm * (1 - f):            # sells pool tokens to the AMM
            pt = P / (1 - f)
            x_new = sqrt(inv * pt)
            y_new = x_new / pt
            dy_in = y_new - y
            dx_out = (x - x_new) * (1 - f)
            self.d += dx_out
            self.y = y_new
            return dx_out - dy_in * P
        return 0.0


def x0_norm(omega: float, L: float = 2.0) -> float:
    """``X(omega) = x0' / (P y)`` after the oracle moves from ``P`` to ``omega P`` with the
    state at its equilibrium for ``P`` (debt ``(L-1)/L * P y``). For ``L = 2`` this is
    ``(9 omega / 8) (1 + sqrt(1 - 8 / (9 omega)))``."""
    k = kappa(L)
    disc = omega * omega - 4 * omega * k * (L - 1) / L
    if disc < 0:
        raise ValueError("oracle ratio below the solvability bound")
    return (omega + sqrt(disc)) / (2 * k)


def price_ratio(omega: float, L: float = 2.0) -> float:
    """AMM quote over the previous price after the oracle moves by ``omega`` from equilibrium:
    ``pi(omega) = X(omega) - (L - 1) / L``."""
    return x0_norm(omega, L) - (L - 1) / L


def step_ratio(omega: float, rho: float, L: float = 2.0) -> float:
    """Theorem 2(c). Equity ratio ``V'/V`` after the oracle moves by ``omega``, the market by
    ``rho``, and zero-fee arbitrage restores the market price; equilibrium start."""
    X = x0_norm(omega, L)
    return L * (2 * sqrt((X - (L - 1) / L) * rho) - X)


def exact_oracle_step_ratio(rho: float, L: float = 2.0) -> float:
    """Theorem 2(c) with ``omega = rho``:
    ``((2L-1) rho / (2L)) (1 + sqrt(1 - 4L(L-1) / ((2L-1)**2 rho)))``."""
    return (2 * L - 1) * rho / (2 * L) * (1 + sqrt(1 - solvability_bound(L) / rho))


def second_order_loss(omega: float, rho: float, L: float = 2.0) -> float:
    """Theorem 2(d): ``(L/4) ((2L-1)(omega-1) - (rho-1))**2`` of equity."""
    return L / 4 * ((2 * L - 1) * (omega - 1) - (rho - 1)) ** 2


def price_response(L: float = 2.0, h: float = 1e-6) -> float:
    """Numerical ``d log(quote) / d log(p_o)`` at equilibrium; Theorem 2(d) gives ``2L - 1``."""
    return (price_ratio(1 + h, L) - price_ratio(1 - h, L)) / (2 * h)
