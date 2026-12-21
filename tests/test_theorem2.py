"""Theorem 2: loss of the releverage AMM."""
import math

import numpy as np
import pytest

from leverage_liquidity.amm import (LevAMM, exact_oracle_step_ratio, kappa, price_ratio,
                                    price_response, second_order_loss, solvability_bound,
                                    step_ratio, x0_norm)
from leverage_liquidity.sim import amm_drag, amm_drag_mean, gbm_ratios

LS = [1.5, 2.0, 3.0]


# ---- (a) the paper's identities ------------------------------------------------------------

@pytest.mark.parametrize("L", LS)
def test_root_equilibrium_and_value(L):
    rng = np.random.default_rng(int(10 * L))
    for _ in range(200):
        y, p = rng.uniform(0.1, 10), rng.uniform(0.1, 10)
        a = LevAMM(y=y, p_o=p, L=L)
        assert a.price() == pytest.approx(p)                         # eq. (15)
        assert a.x0() == pytest.approx((2 * L - 1) / L * p * y)      # eq. (16)
        a.d *= rng.uniform(0.5, 1.0)
        x0 = a.x0()
        assert kappa(L) * x0 ** 2 - p * y * x0 + p * y * a.d == pytest.approx(0, abs=1e-9)
        inv = (x0 - a.d) * y
        assert 2 * math.sqrt(inv * p) - x0 == pytest.approx(x0 / (2 * L - 1))   # (21) = (23)


def test_root_exists_up_to_nine_sixteenths():
    a = LevAMM(y=1.0, p_o=1.0, d=9 / 16 - 1e-12)
    a.x0()
    a.d = 9 / 16 + 1e-9
    with pytest.raises(ValueError):
        a.x0()
    assert solvability_bound(2.0) == pytest.approx(8 / 9)
    assert solvability_bound(2.0) ** 2 == pytest.approx(64 / 81)     # asset return


# ---- (b) arbitrage loss on a fixed curve ---------------------------------------------------

def test_arbitrage_loss_is_a_square():
    rng = np.random.default_rng(2)
    for _ in range(500):
        a = LevAMM(y=2.0, p_o=1.0, d=rng.uniform(0.7, 1.1))
        P = math.exp(rng.uniform(-0.3, 0.3))
        x, y, before = a.x0() - a.d, a.y, a.equity(P)
        profit = a.arb(P)
        loss = before - a.equity(P)
        assert loss == pytest.approx((math.sqrt(P * y) - math.sqrt(x)) ** 2, abs=1e-12)
        assert profit == pytest.approx(loss, abs=1e-12) and loss >= -1e-15


# ---- (c) one oracle step -------------------------------------------------------------------

def test_step_closed_form_matches_simulation():
    rng = np.random.default_rng(7)
    for _ in range(3000):
        om = math.exp(rng.uniform(-0.1, 0.4))
        rho = math.exp(rng.uniform(-0.3, 0.3))
        a = LevAMM(y=2.0, p_o=1.0)
        a.p_o = om
        a.arb(rho)
        assert a.equity(rho) == pytest.approx(step_ratio(om, rho), abs=1e-13)
        assert a.equity(rho) <= 2 * rho - 1 + 1e-13


@pytest.mark.parametrize("L", LS)
def test_exact_oracle_closed_form(L):
    for rho in (0.97, 0.99, 1.0, 1.01, 1.1, 1.5):
        a = LevAMM(y=L, p_o=1.0, L=L)
        a.p_o = rho
        a.arb(rho)
        assert a.equity(rho) == pytest.approx(exact_oracle_step_ratio(rho, L), abs=1e-12)
        assert step_ratio(rho, rho, L) == pytest.approx(exact_oracle_step_ratio(rho, L))
        assert a.equity(rho) == pytest.approx(a.value_formula(), abs=1e-12)


def test_normalised_root_for_leverage_two():
    for om in (0.9, 1.0, 1.2):
        assert x0_norm(om) == pytest.approx(9 * om / 8 * (1 + math.sqrt(1 - 8 / (9 * om))))


# ---- (d) price response and second-order loss ----------------------------------------------

@pytest.mark.parametrize("L", LS)
def test_price_response_is_2L_minus_1(L):
    assert price_response(L) == pytest.approx(2 * L - 1, abs=1e-6)
    assert (price_ratio(1.001, L) - 1) / 0.001 == pytest.approx(2 * L - 1, rel=0.01)


@pytest.mark.parametrize("L", LS)
def test_second_order_loss(L):
    for om, rho in [(1.001, 1.001), (1.001, 1.0), (1.0, 1.001), (0.999, 1.001), (1.002, 1.001)]:
        loss = L * rho - (L - 1) - step_ratio(om, rho, L)
        assert loss == pytest.approx(second_order_loss(om, rho, L), rel=0.03)
    e = 1e-3                                              # exact oracle: L (L - 1)^2 e^2
    assert second_order_loss(1 + e, 1 + e, L) == pytest.approx(L * (L - 1) ** 2 * e * e)


@pytest.mark.parametrize("L", LS)
def test_pass_through_one_over_2L_minus_1_gives_no_second_order_loss(L):
    e = 1e-3
    loss = L * (1 + e) - (L - 1) - step_ratio(1 + e / (2 * L - 1), 1 + e, L)
    assert abs(loss) < 20 * e ** 3


# ---- (e) continuous limits, zero fee -------------------------------------------------------

def test_drag_exact_oracle_is_three_quarters():
    d = amm_drag(gbm_ratios(20_000, 0.5, np.random.default_rng(5)))
    assert d == pytest.approx(0.75, abs=0.001)


def test_drag_smooth_oracle_is_three_eighths():
    mean, se = amm_drag_mean(100_000, 4, np.random.default_rng(11), oracle_steps=100)
    assert mean == pytest.approx(0.375, abs=0.02)


# ---- (f) with a fee ------------------------------------------------------------------------

def test_no_trade_inside_the_band():
    for f in (0.003, 0.018):
        a = LevAMM(y=2.0, p_o=1.0, fee=f)
        for P in (1 - 0.99 * f, 1.0, 1 / (1 - 0.99 * f)):
            y, d = a.y, a.d
            assert a.arb(P) == 0.0 and (a.y, a.d) == (y, d)
        assert a.arb(1 / (1 - 1.5 * f)) > 0


def test_drag_with_fee_tends_to_one_quarter():
    exact, _ = amm_drag_mean(50_000, 8, np.random.default_rng(12), fee_over_step=16)
    smooth, _ = amm_drag_mean(50_000, 8, np.random.default_rng(13), fee_over_step=8,
                              oracle_steps=30)
    assert exact == pytest.approx(0.25, abs=0.035)
    assert smooth == pytest.approx(0.25, abs=0.035)
    assert exact < 0.375 and smooth < 0.375


# ---- committed outputs ---------------------------------------------------------------------

def test_committed_step_error(identities):
    assert identities["t2_step_closed_form"]["worst_abs_error"] < 1e-14
    assert identities["t2_step_closed_form"]["smallest_loss"] >= 0
    for r in identities["t2_exact_oracle"]:
        assert r["sim"] == pytest.approx(r["closed_form"], abs=1e-12)
        assert r["price_response"] == pytest.approx(2 * r["L"] - 1, rel=0.05)


def test_committed_drag_multiples(identities):
    d = {r["case"]: r for r in identities["t2_drag"]}
    assert d["exact oracle, zero fee"]["drag_over_qv"] == pytest.approx(0.75, abs=0.0005)
    for m in (30, 100, 300):
        assert d[f"smooth oracle ({m} steps), zero fee"]["drag_over_qv"] == pytest.approx(
            0.375, abs=0.006)
    for k in (4, 8, 16):
        r = d[f"smooth oracle (30 steps), fee {k} steps"]
        assert 0.25 < r["drag_over_qv"] < 0.28
        assert r["drag_over_qv"] == pytest.approx(0.25 + 0.125 / (1 + math.sqrt(2) * k), abs=0.012)
    for r in identities["t2_drag"]:
        if "approximation" in r:
            assert 0 <= r["approximation"] - r["drag_over_qv"] + 0.001 <= 0.026
