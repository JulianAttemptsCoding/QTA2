import pandas as pd

from analogdex.data.snapshot import (
    chunked,
    is_common_stock_candidate,
    rank_by_median_dollar_volume,
    select_universe,
)


def test_common_stock_candidate_filter():
    base = {
        "symbol": "AAA",
        "name": "AAA Inc. Common Stock",
        "status": "active",
        "tradable": True,
        "class": "us_equity",
        "exchange": "NASDAQ",
    }
    assert is_common_stock_candidate(base)
    assert not is_common_stock_candidate({**base, "name": "AAA Ultra 3X ETF"})
    assert not is_common_stock_candidate({**base, "symbol": "AAA.W", "name": "AAA Warrant"})
    assert not is_common_stock_candidate({**base, "tradable": False})


def test_rank_and_select_universe_excludes_context_until_end():
    bars = pd.DataFrame(
        [
            {"symbol": "SPY", "c": 10.0, "v": 1000},
            {"symbol": "BBB", "c": 5.0, "v": 1000},
            {"symbol": "AAA", "c": 20.0, "v": 1000},
            {"symbol": "CCC", "c": 1.0, "v": 1000},
        ]
    )
    ranked = rank_by_median_dollar_volume(bars)
    assert ranked["symbol"].tolist()[:3] == ["AAA", "SPY", "BBB"]
    assert select_universe(ranked, n_stocks=2) == ["AAA", "BBB", "SPY", "QQQ"]


def test_chunked():
    assert list(chunked(["a", "b", "c"], 2)) == [["a", "b"], ["c"]]
