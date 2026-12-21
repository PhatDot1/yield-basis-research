"""Theorem 3: accounting identity and minimal external inflow."""
import math

import numpy as np

from leverage_liquidity.amm import LevAMM


def _random_path(rng, n=200):
    """A mechanism trading at arbitrary prices on a random reference path."""
    c, h, p = 10.0, 1.0, 1.0
    W0 = c + h * p
    gains = profits = inflow = 0.0
    for _ in range(n):
        a = rng.uniform(-0.2, 0.2)                 # units bought by the mechanism
        q = p * math.exp(rng.uniform(-0.01, 0.01))  # trade price
        s = rng.uniform(0.0, 0.01)                 # external inflow
        c += s - a * q
        h += a
        profits += a * (q - p)
        inflow += s
        p_new = p * math.exp(rng.normal(0, 0.02))
        gains += h * (p_new - p)
        p = p_new
    return W0, c + h * p, gains, profits, inflow


def test_accounting_identity_on_every_path():
    rng = np.random.default_rng(3)
    for _ in range(200):
        W0, WT, gains, profits, inflow = _random_path(rng)
        assert abs(WT - (W0 + gains - profits + inflow)) < 1e-9


def test_inflow_at_least_counterparty_profit_when_tracking():
    rng = np.random.default_rng(4)
    seen = 0
    for _ in range(2000):
        W0, WT, gains, profits, inflow = _random_path(rng, n=20)
        if WT >= W0 + gains:
            seen += 1
            assert inflow >= profits - 1e-12
    assert seen > 50


def test_one_step_tracking_forces_buy_and_hold():
    # (h - N) u >= 0 and (h - N) (-v) >= 0 with u, v > 0 only if h = N.
    N, u, v = 1.0, 0.1, 0.1
    for h in np.linspace(0.5, 1.5, 101):
        ok = (h - N) * u >= 0 and (h - N) * (-v) >= 0
        assert ok == (abs(h - N) < 1e-12)


def test_releverage_amm_counterparties_never_lose():
    # Arbitrage-only flow: every trade of the zero-fee AMM has non-negative counterparty profit.
    rng = np.random.default_rng(5)
    a = LevAMM(y=2.0, p_o=1.0)
    P = 1.0
    for _ in range(2000):
        P *= math.exp(rng.normal(0, 0.003))
        a.p_o = P * math.exp(rng.normal(0, 0.001))
        assert a.arb(P) >= -1e-15


def test_depth_formula_constant_product():
    # (1/2) D p^2 sigma^2 with D = -dh/dp equals sigma^2 V / 8 for a constant-product pool.
    k, p, h = 1.0, 2.0, 1e-6
    hold = lambda q: math.sqrt(k / q)
    depth = -(hold(p + h) - hold(p - h)) / (2 * h)
    V = 2 * math.sqrt(k * p)
    assert abs(0.5 * depth * p * p - V / 8) < 1e-8
