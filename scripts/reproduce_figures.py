"""Reproduce Figs. 3, 7a and 7b of Egorov (2025) on Binance BTCUSDT one-minute candles,
1 January 2023 to 31 October 2024. Writes data/results/figures.json; finished entries are kept,
so an interrupted run resumes.

Usage: python scripts/reproduce_figures.py [data/raw/binance]
"""
import json
import os
import sys

from leverage_liquidity.candles import (fig3_constant_product, fig7a_manual, fig7b_amm,
                                        load_binance_zips, realised_variance)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "raw", "binance")
out = os.path.join(ROOT, "data", "results", "figures.json")
res = json.load(open(out)) if os.path.exists(out) else {}


def save():
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1)


ohlc = load_binance_zips(data_dir)
res["sample"] = realised_variance(ohlc)
save()

FIG3_FEES = [5e-4, 1e-3, 3e-3, 1e-2, 2e-2, 5e-2, 7e-2, 0.12]
FIG7B_FEES = [5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 3e-2, 5e-2, 7e-2, 0.1, 0.14, 0.2]
FIG7A_THETAS = [1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 3e-2, 5e-2, 0.1, 0.15, 0.2, 0.3, 0.5, 0.7]

res.setdefault("fig3", {})
for f in FIG3_FEES:
    if str(f) not in res["fig3"]:
        res["fig3"][str(f)] = fig3_constant_product(ohlc, f)
        print("fig3", f, res["fig3"][str(f)], flush=True)
        save()

res.setdefault("fig7a", {})
for path in ("high_low", "close", "olhc", "mid"):
    res["fig7a"].setdefault(path, {})
    for th in FIG7A_THETAS:
        if str(th) not in res["fig7a"][path]:
            res["fig7a"][path][str(th)] = fig7a_manual(ohlc, th, path)
            print("fig7a", path, th, res["fig7a"][path][str(th)], flush=True)
    save()

res.setdefault("fig7b", {})
for oracle in ("ema600", "open"):
    res["fig7b"].setdefault(oracle, {})
    for f in FIG7B_FEES:
        if str(f) not in res["fig7b"][oracle]:
            res["fig7b"][oracle][str(f)] = fig7b_amm(ohlc, f, oracle)
            print("fig7b", oracle, f, res["fig7b"][oracle][str(f)], flush=True)
            save()
print("wrote", out)
