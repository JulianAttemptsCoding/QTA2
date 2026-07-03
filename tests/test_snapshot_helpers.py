import pandas as pd

from analogdex.data.snapshot import (
    build_snapshot_manifest,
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


def test_build_snapshot_manifest(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "sub" / "b.txt"
    b.parent.mkdir()
    a.write_text("alpha")
    b.write_text("beta")
    manifest = build_snapshot_manifest("r1", [b, a], tmp_path, "gs://bucket/prefix")
    assert manifest["run_id"] == "r1"
    assert manifest["gcs_uri"] == "gs://bucket/prefix/"
    assert [f["relative_path"] for f in manifest["files"]] == ["a.txt", "sub\\b.txt"]
    assert all(len(f["sha256"]) == 64 for f in manifest["files"])
