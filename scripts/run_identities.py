"""Numerical checks of Theorems 1 and 2; writes data/results/identities.json.

Usage: python scripts/run_identities.py
"""
import json
import os

import numpy as np

from leverage_liquidity.amm import (LevAMM, exact_oracle_step_ratio, price_ratio,
                                    second_order_loss, step_ratio)
from leverage_liquidity.sim import (amm_drag_mean, identity_error_constant_product,
                                    identity_error_weighted, identity_stableswap)
from leverage_liquidity.stableswap import centre_lvr_coefficient, lvr_coefficient

SEED = 20261216
rng = np.random.default_rng(SEED)
res = {"seed": SEED}

# Theorem 1(a): constant product, L = 2, fees and interest.
res["t1_constant_product"] = [
    {"steps": n, "worst_abs_error_20_paths":
        max(abs(identity_error_constant_product(n, rng)) for _ in range(20))}
    for n in (100, 1000, 10000, 100000)]

# Theorem 1(a): geometric-mean pools, general L and w.
res["t1_weighted"] = [
    {"L": L, "w": w, "steps": 200000, "error": identity_error_weighted(L, w, 200000, rng)}
    for (L, w) in [(2, 0.5), (3, 1 / 3), (4, 0.25), (2, 0.3), (3, 0.5), (1.5, 2 / 3)]]

# Theorem 1(a), eq. (2.2): stableswap at fixed scale; Proposition 1.4 at the centre.
rows = []
for alpha in (2.0, 10.0, 40.0):
    sim, form, c0, w0 = identity_stableswap(alpha, 100000, rng)
    rows.append({"alpha": alpha, "A": alpha / 4, "sim": sim, "formula": form, "error": sim - form,
                 "centre_8ell_grid": c0, "centre_weight": w0,
                 "centre_8ell_difference": 8 * lvr_coefficient(1.0, alpha),
                 "centre_8ell_closed_form": 8 * centre_lvr_coefficient(alpha / 4)})
res["t1_stableswap"] = rows

# Theorem 2(c): closed form against the simulated AMM on random (omega, rho).
r2 = np.random.default_rng(7)
worst = 0.0
min_loss = float("inf")
for _ in range(20000):
    om = float(np.exp(r2.uniform(-0.1, 0.4)))
    rho = float(np.exp(r2.uniform(-0.3, 0.3)))
    a = LevAMM(y=2.0, p_o=1.0)
    V0 = a.equity(1.0)
    a.p_o = om
    a.arb(rho)
    s = a.equity(rho) / V0
    worst = max(worst, abs(s - step_ratio(om, rho)))
    min_loss = min(min_loss, 2 * rho - 1 - s)
res["t2_step_closed_form"] = {"cases": 20000, "seed": 7, "worst_abs_error": worst,
                              "smallest_loss": min_loss}

# Theorem 2(c), (d): exact oracle, general L; price response.
rows = []
for L in (1.5, 2.0, 3.0):
    for rho in (0.99, 0.999, 1.001, 1.01):
        a = LevAMM(y=L, p_o=1.0, L=L)
        V0 = a.equity(1.0)
        a.p_o = rho
        quote = a.price()
        a.arb(rho)
        rows.append({"L": L, "rho": rho, "sim": a.equity(rho) / V0,
                     "closed_form": exact_oracle_step_ratio(rho, L),
                     "loss": L * rho - (L - 1) - a.equity(rho) / V0,
                     "second_order": second_order_loss(rho, rho, L),
                     "price_response": (quote - 1) / (rho - 1),
                     "price_ratio_closed_form": price_ratio(rho, L)})
res["t2_exact_oracle"] = rows

# Theorem 2(e), (f): drag in units of quadratic variation.
rng = np.random.default_rng(SEED + 1)
drag = []
for label, n, paths, k, m in [
        ("exact oracle, zero fee", 100000, 4, 0, 0),
        ("smooth oracle (30 steps), zero fee", 200000, 8, 0, 30),
        ("smooth oracle (100 steps), zero fee", 200000, 8, 0, 100),
        ("smooth oracle (300 steps), zero fee", 200000, 8, 0, 300),
        ("exact oracle, fee 0.5 steps", 50000, 8, 0.5, 0),
        ("exact oracle, fee 1 step", 50000, 8, 1, 0),
        ("exact oracle, fee 2 steps", 50000, 8, 2, 0),
        ("exact oracle, fee 4 steps", 50000, 8, 4, 0),
        ("exact oracle, fee 8 steps", 50000, 8, 8, 0),
        ("exact oracle, fee 16 steps", 50000, 8, 16, 0),
        ("smooth oracle (30 steps), fee 4 steps", 100000, 16, 4, 30),
        ("smooth oracle (30 steps), fee 8 steps", 100000, 16, 8, 30),
        ("smooth oracle (30 steps), fee 16 steps", 100000, 16, 16, 30)]:
    mean, se = amm_drag_mean(n, paths, rng, fee_over_step=k, oracle_steps=m)
    row = {"case": label, "steps": n, "paths": paths, "fee_over_step": k, "oracle_steps": m,
           "drag_over_qv": mean, "standard_error": se}
    if m == 0 and k > 0:
        row["approximation"] = 0.25 + 0.5 / (1 + 2 ** 0.5 * k)
    drag.append(row)
    print(row, flush=True)
res["t2_drag"] = drag

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "results",
                   "identities.json")
with open(out, "w") as fh:
    json.dump(res, fh, indent=1)
print("wrote", out)
