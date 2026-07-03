import numpy as np
import pandas as pd

from analogdex.data.sessions import to_session_frame


def test_rth_filter_and_bar_indexing():
    # 2024-03-01 is EST (UTC-5): 09:30 NY == 14:30 UTC
    ts = pd.date_range("2024-03-01 13:00", "2024-03-01 21:30", freq="5min", tz="UTC")
    raw = pd.DataFrame({"symbol": "AAA", "t": ts.astype(str),
                        "c": 100.0 + np.arange(len(ts))})
    out = to_session_frame(raw)
    assert out["bar_idx"].min() == 1 and out["bar_idx"].max() == 78
    assert len(out) == 78
    first = out.loc[out.bar_idx == 1, "close"].iloc[0]
    assert first == 100.0 + list(ts).index(pd.Timestamp("2024-03-01 14:30", tz="UTC"))
