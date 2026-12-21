"""Theorem 1: value of a constant-leverage liquidity position."""
import math

import numpy as np
import pytest

from leverage_liquidity.sim import (identity_error_constant_product, identity_error_weighted,
                                    identity_stableswap)
from leverage_liquidity.stableswap import (centre_lvr_coefficient, lvr_coefficient, risky_weight,
                                           ss_D, ss_price, ss_state_at_price)


# ---- (b) discrete releverage ---------------------------------------------------------------

def test_step_shortfall_is_a_square():
    r = np.exp(np.random.default_rng(1).uniform(-3, 3, 100_000))
    gap = r - (2 * np.sqrt(r) - 1)
    assert np.max(np.abs(gap - (np.sqrt(r) - 1) ** 2)) < 1e-12
    assert np.all(gap >= -1e-15)


def test_wipeout_at_one_quarter():
    assert 2 * math.sqrt(0.25) - 1 == 0.0
    assert 2 * math.sqrt(0.2499) - 1 < 0 < 2 * math.sqrt(0.2501) - 1


@pytest.mark.parametrize("L", [2, 3, 4, 5])
def test_releveraged_step_at_most_power(L):
    rho = np.random.default_rng(L).uniform(0.0, 3.0, 50_000)
    assert np.all(L * rho - (L - 1) <= rho ** L + 1e-12)


# ---- (a) continuous releverage -------------------------------------------------------------

def test_identity_constant_product_converges():
    rng = np.random.default_rng(20261216)
    e3 = max(abs(identity_error_constant_product(1_000, rng)) for _ in range(5))
    e5 = max(abs(identity_error_constant_product(100_000, rng)) for _ in range(5))
    assert e5 < 1e-5 < e3 < 2e-3


@pytest.mark.parametrize("L,w", [(2, 0.5), (3, 1 / 3), (4, 0.25), (2, 0.3), (3, 0.5), (1.5, 2 / 3)])
def test_identity_weighted_pool(L, w):
    rng = np.random.default_rng(int(100 * L + 1000 * w))
    assert abs(identity_error_weighted(L, w, 200_000, rng)) < 1e-5


def test_identity_stableswap_fixed_scale():
    sim, form, c0, w0 = identity_stableswap(10.0, 100_000, np.random.default_rng(3))
    assert abs(sim - form) < 5e-5
    assert abs(w0 - 0.5) < 1e-9
    assert abs(c0 - 6.0) < 1e-3


def test_drag_is_twice_pool_loss_when_Lw_is_one():
    # Corollary 1.2: L * w (1 - w) / 2 with w = 1 / L; one quarter for L = 2, twice one eighth.
    for L in (1.5, 2.0, 3.0, 4.0):
        w = 1 / L
        assert L * w / 2 - L * (w * (1 - w) / 2) - L ** 2 * w ** 2 / 2 == pytest.approx(
            -L * w * (1 - w) / 2)
    assert 2 * (0.5 * 0.5 / 2) == 0.25 == 2 * (1 / 8)


# ---- Proposition 1.4: stableswap centre ----------------------------------------------------

@pytest.mark.parametrize("A", [0.01, 0.5, 2.5, 10.0, 100.0])
def test_stableswap_centre_coefficient(A):
    alpha = 4 * A
    x0, x1 = ss_state_at_price(1.0, 2.0, alpha)
    assert x0 == pytest.approx(1.0, abs=1e-9) and x1 == pytest.approx(1.0, abs=1e-9)
    assert ss_D(1.0, 1.0, alpha) == pytest.approx(2.0)
    assert ss_price(1.0, 1.0, 2.0, alpha) == pytest.approx(1.0)
    assert risky_weight(1.0, alpha) == pytest.approx(0.5, abs=1e-9)
    assert lvr_coefficient(1.0, alpha) == pytest.approx(centre_lvr_coefficient(A), rel=2e-6)


def test_stableswap_centre_limits():
    assert centre_lvr_coefficient(0.0) == 1 / 8          # constant product
    assert 8 * centre_lvr_coefficient(2.5) == 6.0        # deployed A


# ---- committed outputs ---------------------------------------------------------------------

def test_committed_identity_errors(identities):
    cp = {r["steps"]: r["worst_abs_error_20_paths"] for r in identities["t1_constant_product"]}
    assert cp[100_000] < 3e-6
    assert cp[100_000] < cp[10_000] < cp[1_000] < cp[100]
    assert max(abs(r["error"]) for r in identities["t1_weighted"]) < 2e-6
    for r in identities["t1_stableswap"]:
        assert abs(r["error"]) < 2e-5
        assert r["centre_8ell_difference"] == pytest.approx(r["centre_8ell_closed_form"], rel=1e-6)
        assert r["centre_8ell_closed_form"] == 1 + 2 * r["A"]
