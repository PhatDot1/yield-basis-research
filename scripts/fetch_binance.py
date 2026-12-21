"""Download the Binance BTCUSDT one-minute candles used by the figure reproductions.

Source: https://data.binance.vision (public archive of spot klines, one zip per month).
The files are written to ``data/raw/binance/`` (git-ignored). Each zip is checked against the
``.CHECKSUM`` file published next to it.

Usage: python scripts/fetch_binance.py [--start 2023-01] [--end 2024-10] [--out data/raw/binance]
"""
from __future__ import annotations

import argparse
import hashlib
import os
import urllib.request

BASE = "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m"


def months(start: str, end: str):
    y, m = map(int, start.split("-"))
    ye, me = map(int, end.split("-"))
    while (y, m) <= (ye, me):
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "leverage-liquidity"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2023-01")
    ap.add_argument("--end", default="2024-10")
    ap.add_argument("--out", default=os.path.join("data", "raw", "binance"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for ym in months(args.start, args.end):
        name = f"BTCUSDT-1m-{ym}.zip"
        path = os.path.join(args.out, name)
        if os.path.exists(path):
            print("have", name)
            continue
        body = get(f"{BASE}/{name}")
        want = get(f"{BASE}/{name}.CHECKSUM").decode().split()[0]
        if hashlib.sha256(body).hexdigest() != want:
            raise SystemExit(f"checksum mismatch for {name}")
        with open(path, "wb") as fh:
            fh.write(body)
        print("wrote", name, len(body))


if __name__ == "__main__":
    main()
