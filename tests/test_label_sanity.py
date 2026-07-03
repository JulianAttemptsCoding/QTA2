import pandas as pd

from analogdex.label_sanity import entropy_by_ticker_slot, shannon_entropy, summarize_labels


def test_summarize_labels_flags_none_kill_and_warn():
    sym = pd.DataFrame({"symbol": ["none"] * 4 + ["linear"] * 6})
    got = summarize_labels(sym)
    assert got["kill_none"]
    assert not got["warn_single_label"]

    sym2 = pd.DataFrame({"symbol": ["linear"] * 8 + ["sine"] * 2})
    got2 = summarize_labels(sym2)
    assert not got2["kill_none"]
    assert got2["warn_single_label"]


def test_entropy_by_ticker_slot():
    sym = pd.DataFrame(
        {
            "ticker": ["AAA"] * 4,
            "anchor": [36] * 4,
            "symbol": ["linear", "linear", "sine", "sine"],
        }
    )
    assert shannon_entropy(sym["symbol"]) == 1.0
    ent = entropy_by_ticker_slot(sym)
    assert ent.loc[0, "entropy_bits"] == 1.0
    assert ent.loc[0, "top_frac"] == 0.5
