"""Loading of one-minute candles and the reproduction of Figs. 3, 7a and 7b of Egorov (2025).

A candle array has columns ``(time in seconds, open, high, low, close)``.

Method of the paper, as stated there: the mechanism is arbitraged against an infinitely deep
market whose price moves between the highs and lows of the candles; all volume is arbitrage;
no trade occurs if the arbitrage profit is below a threshold (0.03 %). Here the market visits
the high and then the low of each candle, and the threshold is applied as a shift of the price
the arbitrageur trades to: ``high * (1 - threshold)`` and ``low * (1 + threshold)``.
"""

from __future__ import annotations

import csv
import io
import os
import zipfile
from math import exp, log, sqrt

import numpy as np

from .amm import LevAMM

__all__ = ["YEAR", "load_binance_zips", "load_fixture", "save_fixture", "years",
           "realised_variance", "fig3_constant_product", "fig7a_manual", "fig7b_amm",
           "THRESHOLD"]

YEAR = 365 * 86400.0
THRESHOLD = 3e-4


def load_binance_zips(data_dir: str) -> np.ndarray:
    """Read every ``*.zip`` of Binance spot klines in ``data_dir`` (files as published on
    data.binance.vision) into one array sorted by time."""
    rows = []
    for fn in sorted(os.listdir(data_dir)):
        if not fn.endswith(".zip"):
            continue
        with zipfile.ZipFile(os.path.join(data_dir, fn)) as z:
            for name in z.namelist():
                with z.open(name) as fh:
                    for r in csv.reader(io.TextIOWrapper(fh)):
                        try:
                            t = float(r[0])
                        except ValueError:
                            continue                      # header line
                        if t > 1e14:                      # microsecond timestamps
                            t /= 1000.0
                        rows.append((t / 1000.0, float(r[1]), float(r[2]), float(r[3]),
                                     float(r[4])))
    a = np.array(rows)
    return a[np.argsort(a[:, 0])]


def save_fixture(path: str, ohlc: np.ndarray) -> None:
    """Store candles exactly as integer seconds and integer cents."""
    np.savez_compressed(path, t=ohlc[:, 0].astype(np.int64),
                        ohlc_cents=np.rint(ohlc[:, 1:5] * 100).astype(np.int32))


def load_fixture(path: str) -> np.ndarray:
    z = np.load(path)
    return np.column_stack([z["t"].astype(float), z["ohlc_cents"].astype(float) / 100.0])


def years(ohlc: np.ndarray) -> float:
    return float((ohlc[-1, 0] - ohlc[0, 0] + 60) / YEAR)


def realised_variance(ohlc: np.ndarray) -> dict:
    """Realised variance per year of log closes at several sampling intervals, and of the
    high-then-low path."""
    t, o, h, l, c = ohlc.T
    T = years(ohlc)
    out = {"years": T, "candles": int(len(t)), "first_open": float(o[0]),
           "last_close": float(c[-1])}
    lc = np.log(c)
    for name, k in [("1m", 1), ("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240), ("1d", 1440)]:
        d = np.diff(lc[::k])
        out[f"rv_close_{name}"] = float(np.sum(d * d) / T)
    zz = np.empty(2 * len(t))
    zz[0::2] = np.log(h)
    zz[1::2] = np.log(l)
    d = np.diff(zz)
    out["rv_high_low_path"] = float(np.sum(d * d) / T)
    return out


def _high_low_path(ohlc: np.ndarray) -> list:
    p = np.empty(2 * len(ohlc))
    p[0::2] = ohlc[:, 2]
    p[1::2] = ohlc[:, 3]
    return p.tolist()


def fig3_constant_product(ohlc: np.ndarray, fee: float, threshold: float = THRESHOLD) -> float:
    """Fig. 3: yearly growth of ``sqrt(x y)`` of a constant-product pool with fee on input,
    arbitrage-only flow on the high-then-low path."""
    o = ohlc[:, 1]
    x, y = 1.0, 1.0 / o[0]
    g = 1 - fee
    for p in _high_low_path(ohlc):
        pp = x / y
        if p * (1 - threshold) * g > pp:
            pe = p * (1 - threshold) * g
            xn = sqrt(x * y * pe)
            x, y = x + (xn - x) / g, xn / pe
        elif p * (1 + threshold) < pp * g:
            pe = p * (1 + threshold) / g
            xn = sqrt(x * y * pe)
            yn = xn / pe
            x, y = xn, y + (yn - y) / g
    return float((sqrt(x * y) / sqrt(1.0 / o[0])) ** (1 / years(ohlc)) - 1)


def _loss_per_year(log_rel: float, T: float) -> float:
    return 1 - exp(log_rel / T)


def fig7a_manual(ohlc: np.ndarray, theta: float, path: str = "high_low") -> dict:
    """Fig. 7a: leverage restored to 2 whenever the price has moved by more than ``theta``
    since the last releverage; fee-free constant-product collateral. Each interval multiplies
    equity by ``2 sqrt(r) - 1`` (Theorem 1(b)). ``path`` selects the within-candle path:
    ``high_low``, ``close``, ``olhc`` (open, then low and high in the order implied by the
    candle's direction, then close) or ``mid`` (geometric mean of high and low)."""
    t, o, h, l, c = ohlc.T
    if path == "high_low":
        pl = _high_low_path(ohlc)
    elif path == "close":
        pl = c.tolist()
    elif path == "mid":
        pl = np.sqrt(h * l).tolist()
    elif path == "olhc":
        p = np.empty(4 * len(t))
        up = c >= o
        p[0::4] = o
        p[1::4] = np.where(up, l, h)
        p[2::4] = np.where(up, h, l)
        p[3::4] = c
        pl = p.tolist()
    else:
        raise ValueError(path)
    logV, ref, n = 0.0, o[0], 0
    hi, lo = 1 + theta, 1 - theta
    for x in pl:
        r = x / ref
        if r > hi or r < lo:
            logV += log(2 * sqrt(r) - 1)
            ref = x
            n += 1
    logV += log(2 * sqrt(c[-1] / ref) - 1)
    return {"loss": _loss_per_year(logV - log(c[-1] / o[0]), years(ohlc)), "releverages": n}


def fig7b_amm(ohlc: np.ndarray, fee: float, oracle: str = "ema600",
              threshold: float = THRESHOLD) -> dict:
    """Fig. 7b: the releverage AMM with fee on output, collateral value ``sqrt(p)``,
    arbitraged at each candle's high then low. ``oracle``: ``ema600`` is the square root of an
    exponential average of closes with a 600 s half-life, using closes up to the previous
    candle; ``open`` is the square root of the candle's open."""
    t, o, h, l, c = ohlc.T
    sqh = (np.sqrt(h / o[0]) * (1 - threshold)).tolist()
    sql = (np.sqrt(l / o[0]) * (1 + threshold)).tolist()
    if oracle == "open":
        orc = np.sqrt(o / o[0]).tolist()
    elif oracle == "ema600":
        al = 0.5 ** (60 / 600.0)
        ema = np.empty(len(t))
        e = o[0]
        for i, ci in enumerate(c.tolist()):
            ema[i] = e
            e = al * e + (1 - al) * ci
        orc = np.sqrt(ema / o[0]).tolist()
    else:
        raise ValueError(oracle)
    a = LevAMM(y=2.0, p_o=1.0, L=2.0, fee=fee)
    V0 = a.equity(1.0)
    trades = 0
    for i in range(len(orc)):
        a.p_o = orc[i]
        if a.arb(sqh[i]):
            trades += 1
        if a.arb(sql[i]):
            trades += 1
    Pc = sqrt(c[-1] / o[0])
    rel = log(a.equity(Pc) / V0) - log(c[-1] / o[0])
    return {"loss": _loss_per_year(rel, years(ohlc)), "trades": trades}
