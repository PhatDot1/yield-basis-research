"""Path simulations that check Theorems 1 and 2 numerically.

All functions take a ``numpy.random.Generator`` so that results are reproducible from a seed.
"""

from __future__ import annotations

from math import exp, log, sqrt

import numpy as np

from .amm import LevAMM
from .stableswap import ss_state_at_price

__all__ = ["gbm_ratios", "identity_error_constant_product", "identity_error_weighted",
           "stableswap_tables", "identity_stableswap", "amm_drag", "amm_drag_mean"]


def gbm_ratios(n: int, sigma: float, rng: np.random.Generator, T: float = 1.0,
               mu: float = 0.0) -> np.ndarray:
    """Gross returns of a geometric Brownian motion over ``n`` equal steps of ``[0, T]``."""
    dt = T / n
    return np.exp((mu - 0.5 * sigma ** 2) * dt + sigma * sqrt(dt) * rng.standard_normal(n))


def identity_error_constant_product(n: int, rng: np.random.Generator, sigma: float = 0.6,
                                    mu: float = 0.3, fee_log: float = 0.05,
                                    borrow: float = 0.03) -> float:
    """Theorem 1(a), constant product, ``L = 2``, releverage at every step, pool fee growth
    ``fee_log`` (log, per year) and borrow ``borrow`` (simple, per year). Returns
    ``log(V_T/V_0) - [log(p_T/p_0) - QV/4 + 2F - B]``."""
    r = gbm_ratios(n, sigma, rng, mu=mu)
    lhs = np.sum(np.log(2 * np.exp(fee_log / n) * np.sqrt(r) - (1 + borrow / n)))
    qv = np.sum(np.log(r) ** 2)
    rhs = np.sum(np.log(r)) - qv / 4 + 2 * fee_log - borrow
    return float(lhs - rhs)


def identity_error_weighted(L: float, w: float, n: int, rng: np.random.Generator,
                            sigma: float = 0.5, mu: float = 0.1) -> float:
    """Theorem 1(a) for a fee-free geometric-mean pool of weight ``w`` at leverage ``L``:
    ``log V = L w log p - (L (L - 1) / 2) w**2 QV``. Returns simulation minus formula."""
    r = gbm_ratios(n, sigma, rng, mu=mu)
    g = L * r ** w - (L - 1)
    if np.any(g <= 0):
        raise ValueError("position wiped out on this path")
    qv = np.sum(np.log(r) ** 2)
    return float(np.sum(np.log(g)) - (L * w * np.sum(np.log(r)) - L * (L - 1) / 2 * w * w * qv))


def stableswap_tables(alpha: float, lo: float = -1.2, hi: float = 1.2, m: int = 4001):
    """Pool value, asset weight and loss-versus-rebalancing coefficient of a fee-free
    stableswap pool (``D = 2``, fixed scale) on a grid of log prices."""
    lp = np.linspace(lo, hi, m)
    X0 = np.empty(m)
    X1 = np.empty(m)
    for i, l in enumerate(lp):
        X0[i], X1[i] = ss_state_at_price(exp(l), 2.0, alpha)
    pi = np.exp(lp)
    Vc = X0 + pi * X1
    w = pi * X1 / Vc
    ell = pi ** 2 * np.abs(np.gradient(X1, pi)) / (2 * Vc)
    return lp, Vc, w, ell


def identity_stableswap(alpha: float, n: int, rng: np.random.Generator, sigma: float = 0.5):
    """Theorem 1(a), eq. (2.2), for a stableswap pool at fixed scale, ``L = 2``. Returns
    ``(simulated log V, formula, 8 * ell at the centre, weight at the centre)``."""
    lp, Vc, w, ell = stableswap_tables(alpha)
    dl = -0.5 * sigma ** 2 / n + sigma * sqrt(1 / n) * rng.standard_normal(n)
    l = np.clip(np.concatenate([[0.0], np.cumsum(dl)]), -1.1, 1.1)
    dl = np.diff(l)
    vc = np.interp(l, lp, Vc)
    sim = float(np.sum(np.log(2 * vc[1:] / vc[:-1] - 1)))
    wk = np.interp(l[:-1], lp, w)
    ek = np.interp(l[:-1], lp, ell)
    q = dl ** 2
    L = 2
    form = float(np.sum(L * wk * dl) + np.sum((L * wk / 2 - L * L * wk * wk / 2) * q)
                 - L * np.sum(ek * q))
    return sim, form, float(np.interp(0.0, lp, ell) * 8), float(np.interp(0.0, lp, w))


def amm_drag(ratios: np.ndarray, fee: float = 0.0, oracle_steps: float = 0.0,
             L: float = 2.0) -> float:
    """Drag of the releverage AMM against the asset, in units of realised quadratic variation.

    The collateral is a fee-free constant-product pool token (value ``sqrt(p)``). At each step
    the market moves, the oracle is set, and arbitrage runs. ``oracle_steps = 0`` is the exact
    oracle; ``m > 0`` is an exponential average of the collateral value with weight
    ``exp(-1/m)`` per step. Returns ``-(log(V_T/V_0) - log(p_T/p_0)) / QV``.
    """
    a = LevAMM(y=L, p_o=1.0, L=L, fee=fee)
    P = 1.0
    V0 = a.equity(P)
    e = 1.0
    al = 0.0 if oracle_steps == 0 else exp(-1.0 / oracle_steps)
    for rk in np.sqrt(ratios).tolist():
        P *= rk
        e = al * e + (1 - al) * P
        a.p_o = e
        a.arb(P)
    lr = np.log(ratios)
    return float(-(log(a.equity(P) / V0) - np.sum(lr)) / np.sum(lr ** 2))


def amm_drag_mean(n: int, paths: int, rng: np.random.Generator, sigma: float = 0.5,
                  fee_over_step: float = 0.0, oracle_steps: float = 0.0):
    """Mean and standard error of :func:`amm_drag` over ``paths`` independent paths, with the
    fee given as a multiple of the per-step volatility ``sigma / sqrt(n)``."""
    fee = fee_over_step * sigma / sqrt(n)
    v = [amm_drag(gbm_ratios(n, sigma, rng), fee, oracle_steps) for _ in range(paths)]
    return float(np.mean(v)), float(np.std(v) / sqrt(paths))
