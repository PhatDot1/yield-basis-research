import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(*parts):
    with open(os.path.join(ROOT, *parts)) as fh:
        return json.load(fh)


@pytest.fixture(scope="session")
def identities():
    return _load("data", "results", "identities.json")


@pytest.fixture(scope="session")
def figures():
    return _load("data", "results", "figures.json")


@pytest.fixture(scope="session")
def readoff():
    return _load("data", "paper_readoff.json")


@pytest.fixture(scope="session")
def january():
    from leverage_liquidity.candles import load_fixture
    return load_fixture(os.path.join(ROOT, "tests", "fixtures", "btcusdt_1m_2023-01.npz"))
