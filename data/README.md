# Data

## What is committed

| File | Content |
| --- | --- |
| `results/identities.json` | Output of `scripts/run_identities.py` (seed 20261216): identity errors of Theorem 1, the step closed form and the drag multiples of Theorem 2. |
| `results/figures.json` | Output of `scripts/reproduce_figures.py` on the full candle sample: realised variance, Fig. 3, Fig. 7a, Fig. 7b. |
| `paper_readoff.json` | Values read off Figs. 3, 7a and 7b of Egorov (2025) by eye, with the stated reading error. |
| `../tests/fixtures/btcusdt_1m_2023-01.npz` | One month of candles (January 2023, 44,640 rows), stored exactly as integer seconds and integer cents. Used by the tests. |

Bulk candle data is not committed. `data/raw/` is git-ignored.

## Candles

Source: the public Binance archive, `https://data.binance.vision`, spot klines, BTCUSDT, one-minute
interval, one zip per month, January 2023 to October 2024 (22 files, 964,720 candles). Each zip is
published with a `.CHECKSUM` file holding its SHA-256.

Fetch (about 45 MB, written to `data/raw/binance/`, each file checked against its checksum):

    python scripts/fetch_binance.py --start 2023-01 --end 2024-10

Columns used: open time, open, high, low, close.

## Reproduce

    python scripts/run_identities.py
    python scripts/reproduce_figures.py         # full sample; the longest of the three
    python scripts/make_fixture.py data/raw/binance 2023-01

`reproduce_figures.py` keeps finished entries of `results/figures.json`, so an interrupted run
resumes. Delete the file to recompute everything.

The test suite checks the committed results against the paper's numbers and recomputes a subset
on the fixture. With the full candles present,

    LL_BINANCE_DIR=data/raw/binance pytest -m full

recomputes one value of each figure on the full sample and compares it with `results/figures.json`.
