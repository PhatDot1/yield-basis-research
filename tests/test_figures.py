"""Reproduction of Figs. 3, 7a and 7b of Egorov (2025)."""
import os

import pytest

from leverage_liquidity.candles import (fig3_constant_product, fig7a_manual, fig7b_amm,
                                        load_binance_zips, realised_variance)


# ---- committed full-sample results against the values read off the paper's figures ----------

def test_sample(figures):
    s = figures["sample"]
    assert s["candles"] == 964_720 and s["first_open"] == 16541.77 and s["last_close"] == 70292.01
    assert s["years"] == pytest.approx(1.8356, abs=1e-4)
    for k, v in {"1m": 0.232, "15m": 0.217, "1h": 0.218, "4h": 0.226, "1d": 0.231}.items():
        assert s[f"rv_close_{k}"] == pytest.approx(v, abs=5e-4)
    assert s["rv_high_low_path"] == pytest.approx(1.13, abs=0.005)


def test_fig3_against_readoff(figures, readoff):
    got, want = figures["fig3"], readoff["fig3"]
    assert set(got) == set(want)
    for fee, v in want.items():
        tol = 0.001 if float(fee) <= 0.05 else 0.0045
        assert got[fee] == pytest.approx(v, abs=tol), fee
    table = {"0.0005": 0.0182, "0.001": 0.0228, "0.003": 0.0270, "0.01": 0.0291,
             "0.02": 0.0303, "0.05": 0.0316, "0.07": 0.0339, "0.12": 0.0300}
    for fee, v in table.items():
        assert got[fee] == pytest.approx(v, abs=5e-5)


def test_fig3_plateau_is_one_eighth_of_realised_variance(figures):
    s = figures["sample"]
    lo, hi = s["rv_close_15m"] / 8, s["rv_close_1m"] / 8
    assert (round(lo, 3), round(hi, 3)) == (0.027, 0.029)
    for fee in ("0.003", "0.01", "0.02"):
        assert lo - 0.001 < figures["fig3"][fee] < hi + 0.002


def test_fig7b_against_readoff(figures, readoff):
    got, want = figures["fig7b"]["ema600"], readoff["fig7b"]
    assert set(got) == set(want)
    for fee, v in want.items():
        tol = 0.0011 if float(fee) <= 0.02 else 0.009
        assert got[fee]["loss"] == pytest.approx(v, abs=tol), fee
    table = {"0.0005": 0.0619, "0.001": 0.0592, "0.002": 0.0574, "0.005": 0.0564, "0.01": 0.0567,
             "0.02": 0.0564, "0.03": 0.0567, "0.05": 0.0612, "0.07": 0.0659, "0.1": 0.0615,
             "0.14": 0.0664, "0.2": 0.0856}
    for fee, v in table.items():
        assert got[fee]["loss"] == pytest.approx(v, abs=5e-5)
    # shape: local maximum at 7 %, dip at 10 %
    assert got["0.07"]["loss"] > got["0.05"]["loss"] and got["0.07"]["loss"] > got["0.1"]["loss"]


def test_fig7b_level_is_one_quarter_of_realised_variance(figures):
    s = figures["sample"]
    lo, hi = s["rv_close_15m"] / 4, s["rv_close_1m"] / 4
    assert (round(lo, 3), round(hi, 3)) == (0.054, 0.058)
    for fee in ("0.002", "0.005", "0.01", "0.02", "0.03"):
        assert lo < figures["fig7b"]["ema600"][fee]["loss"] < hi


def test_fig7b_candle_open_oracle_is_higher_at_small_fees(figures):
    ema, opn = figures["fig7b"]["ema600"], figures["fig7b"]["open"]
    table = {"0.0005": 0.158, "0.001": 0.129, "0.002": 0.105, "0.005": 0.083, "0.01": 0.073,
             "0.02": 0.069, "0.03": 0.067, "0.05": 0.067, "0.07": 0.070, "0.1": 0.066,
             "0.14": 0.069, "0.2": 0.087}
    for fee, v in table.items():
        assert opn[fee]["loss"] == pytest.approx(v, abs=6e-4)
    assert 2.0 < opn["0.0005"]["loss"] / ema["0.0005"]["loss"] < 3.0
    assert 2.0 < opn["0.001"]["loss"] / ema["0.001"]["loss"] < 3.0
    for fee in ema:
        assert opn[fee]["loss"] > ema[fee]["loss"]


def test_fig7a_plateau_and_ends(figures, readoff):
    r = readoff["fig7a"]
    plateau = ["0.01", "0.02", "0.03", "0.05", "0.1", "0.15"]
    hl = [figures["fig7a"]["high_low"][k]["loss"] for k in plateau]
    cl = [figures["fig7a"]["close"][k]["loss"] for k in plateau]
    assert (round(min(hl), 3), round(max(hl), 3)) == (0.053, 0.086)
    assert (round(min(cl), 3), round(max(cl), 3)) == (0.056, 0.066)
    assert r["plateau_low"] - 0.001 <= min(cl) and max(cl) <= r["plateau_high"] + 0.001
    small = {p: round(figures["fig7a"][p]["0.001"]["loss"], 3)
             for p in ("mid", "close", "olhc", "high_low")}
    assert small == {"mid": 0.041, "close": 0.057, "olhc": 0.119, "high_low": 0.203}
    assert min(small.values()) < r["at_0.001"] < max(small.values())
    # the rise at large thresholds in the paper's figure is not reproduced
    for p in figures["fig7a"]:
        assert figures["fig7a"][p]["0.7"]["loss"] < 0.08 < r["at_0.7"]
        assert figures["fig7a"][p]["0.2"]["releverages"] < 20


# ---- regression of the code on the committed one-month fixture -------------------------------

def test_fixture(january):
    assert january.shape == (44640, 5)
    assert january[0, 1] == 16541.77 and january[-1, 4] == 23125.13
    rv = realised_variance(january)
    assert rv["rv_close_1m"] == pytest.approx(0.2022302726, abs=1e-9)
    assert rv["rv_high_low_path"] == pytest.approx(1.3210976534, abs=1e-9)


def test_fig3_on_fixture(january):
    assert fig3_constant_product(january, 0.003) == pytest.approx(0.026628357430, abs=1e-10)
    assert fig3_constant_product(january, 0.01) == pytest.approx(0.026856108373, abs=1e-10)


def test_fig7b_on_fixture(january):
    r = fig7b_amm(january, 0.001, "ema600")
    assert r["loss"] == pytest.approx(0.052289879681, abs=1e-10) and r["trades"] == 12022
    r = fig7b_amm(january, 0.01, "ema600")
    assert r["loss"] == pytest.approx(0.051981723728, abs=1e-10) and r["trades"] == 1966
    r = fig7b_amm(january, 0.001, "open")
    assert r["loss"] == pytest.approx(0.117008169250, abs=1e-10) and r["trades"] == 12827


def test_fig7a_on_fixture(january):
    r = fig7a_manual(january, 0.01, "high_low")
    assert r["loss"] == pytest.approx(0.088381172369, abs=1e-10) and r["releverages"] == 196
    r = fig7a_manual(january, 0.05, "close")
    assert r["loss"] == pytest.approx(0.050632737235, abs=1e-10) and r["releverages"] == 7


# ---- full recomputation, when the candles are present ----------------------------------------

@pytest.mark.full
@pytest.mark.skipif(not os.environ.get("LL_BINANCE_DIR"), reason="LL_BINANCE_DIR not set")
def test_full_sample_recomputed(figures):
    ohlc = load_binance_zips(os.environ["LL_BINANCE_DIR"])
    assert realised_variance(ohlc)["rv_close_1m"] == pytest.approx(
        figures["sample"]["rv_close_1m"], rel=1e-12)
    assert fig3_constant_product(ohlc, 0.003) == pytest.approx(figures["fig3"]["0.003"], rel=1e-9)
    assert fig7b_amm(ohlc, 0.005, "ema600")["loss"] == pytest.approx(
        figures["fig7b"]["ema600"]["0.005"]["loss"], rel=1e-9)
    assert fig7a_manual(ohlc, 0.05, "close")["loss"] == pytest.approx(
        figures["fig7a"]["close"]["0.05"]["loss"], rel=1e-9)
