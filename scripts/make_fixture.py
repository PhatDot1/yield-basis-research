"""Write the test fixture: one month of candles stored exactly (integer seconds, integer cents).

Usage: python scripts/make_fixture.py <dir with BTCUSDT-1m-2023-01.zip> [month]
"""
import os
import shutil
import sys
import tempfile

from leverage_liquidity.candles import load_binance_zips, save_fixture

src = sys.argv[1]
month = sys.argv[2] if len(sys.argv) > 2 else "2023-01"
name = f"BTCUSDT-1m-{month}.zip"
with tempfile.TemporaryDirectory() as tmp:
    shutil.copy(os.path.join(src, name), os.path.join(tmp, name))
    ohlc = load_binance_zips(tmp)
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests", "fixtures",
                   f"btcusdt_1m_{month}.npz")
save_fixture(out, ohlc)
print("wrote", out, len(ohlc), "candles", os.path.getsize(out), "bytes")
