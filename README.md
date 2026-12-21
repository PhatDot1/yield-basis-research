# Yield Basis | Leveraged liquidity

Companion to **Yield Basis: A Technical Dive into Leveraged Liquidity** by Patrick S J Loughran, Elliptic Research. This repository reproduces selected parts of the review of Michael Egorov’s *Eliminating impermanent loss by leveraged liquidity* (2025).

## What does 2× leverage cancel?

In the constant-product illustration, let r be the final asset price divided by its starting price. Start with one unit of equity and borrow one unit to hold two units of LP value. Before the next reset, ignoring fees and interest, equity is 2√r − 1. The asset is worth r. Their difference is

    r − (2√r − 1) = (√r − 1)².

For a 21% price rise, the asset ends at 1.21 and the position at 1.20. For a 19% fall, the asset ends at 0.81 and the position at 0.80. In either case the gap is 1% of starting equity. These are one-step illustrations. Yield Basis uses a second AMM to adjust leverage, and its actual pool curve, rebalancing, fees and financing affect returns.

![One-step tracking shortfall](docs/tracking-gap.png)

## What reproduced?

The archived computations use 964,720 one-minute BTCUSDT candles from January 2023 through October 2024. The comparison values were read from the source paper’s charts.

| Source figure | Recomputed | Chart reading |
|---|---:|---:|
| 3, growth in √(xy) at 0.3% fee | 0.0270 | 0.028 |
| 7b, averaged oracle at 0.5% fee | 0.0564 | 0.0554 |

For figure 7a only the plateau reproduced. At wide thresholds the sample contained too few resets for a useful comparison. See [data and methods](data/README.md), [archived results](data/results/figures.json) and [chart readings](data/paper_readoff.json).

![BTC sample comparison](docs/btc-comparison.png)

The Figure 3 model measures annualised growth of the pool’s geometric mean reserves under arbitrage-only flow. Figure 7b measures annualised tracking loss against the asset. Compare each row with its own paper reading. The two rows measure different quantities.

## Reproduce locally

From the repository root with Python 3.10+ and uv installed, run

    uv run --extra dev pytest -q
    uv run scripts/run_identities.py

Tests use committed results and a January 2023 sample. For an independent full-data run, use a fresh working copy, download the public Binance archives and run

    uv run scripts/fetch_binance.py
    uv run --extra dev pytest -m full

The full test checks selected values. To regenerate all figure entries, move data/results/figures.json aside first because the script resumes existing output. Then run

    uv run scripts/reproduce_figures.py

## What Lean checks

[Discrete](lean/LeverageLiquidity/Discrete.lean) covers the single-step identity and path inequalities. [LevAMM](lean/LeverageLiquidity/LevAMM.lean) checks algebra for the releverage mechanism. [Stableswap](lean/LeverageLiquidity/Stableswap.lean) covers centre identities. [Impossibility](lean/LeverageLiquidity/Impossibility.lean) gives an accounting identity and the assumptions behind a one-step tracking result.

With elan and Bash installed, fetch the pinned Mathlib cache and run the proof and axiom checks.

    (cd lean && lake exe cache get)
    bash lean/scripts/check.sh

The proofs cover selected algebra. The simulation outputs, chart readings, stochastic limits and deployed contracts are outside the proof scope. This release excludes withdrawal code, solver verification, oracle manipulation experiments and security assessments. It makes no claim about the safety of any deployment.

## Attribution

The analysis applies published mathematics. See Egorov (2025), Milionis, Moallemi, Roughgarden and Zhang, [Automated Market Making and Loss-Versus-Rebalancing](https://arxiv.org/abs/2208.06046), and Avellaneda and Zhang, *Path-Dependence of Leveraged ETF Returns* (2010). AI systems assisted with the research and preparation of the reproducibility materials. Original code is provided under the [MIT licence](LICENSE). Market data is attributed separately in the data notes.
