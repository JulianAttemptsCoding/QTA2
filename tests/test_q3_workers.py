import numpy as np
import pandas as pd

from analogdex.infra.gcs import gcs_join, parse_gs_uri
from analogdex.infra.vertex_submit import build_custom_job_body
from analogdex.q3 import available_fit_shards, expected_anchor_counts, knn_windows_for_ticker, quarter_label, valid_anchor_count


def _session_frame():
    rows = []
    for day in pd.to_datetime(["2023-07-03", "2023-10-02"]).date:
        for idx in range(1, 79):
            rows.append({"ticker": "AAA", "session_date": day, "bar_idx": idx, "close": 100 + idx})
    return pd.DataFrame(rows)


def test_gcs_uri_helpers():
    assert parse_gs_uri("gs://bucket/a/b") == ("bucket", "a/b")
    assert gcs_join("gs://bucket/a/", "/b", "c") == "gs://bucket/a/b/c"


def test_q3_shards_and_knn_windows():
    sf = _session_frame()
    assert quarter_label("2023-07-03") == "2023Q3"
    assert available_fit_shards(sf) == [("AAA", "2023Q3"), ("AAA", "2023Q4")]
    assert expected_anchor_counts(sf)["n_anchors"].sum() == 8
    out = knn_windows_for_ticker(sf, "AAA")
    assert len(out) == 8
    assert all(f"w_{i:02d}" in out.columns for i in range(36))
    assert np.isfinite(out.loc[out["anchor"] == 48, "fwd_24"]).all()


def test_valid_anchor_count_respects_missing_bar_idx():
    sf = _session_frame()
    gap = sf[~((sf["session_date"] == pd.Timestamp("2023-07-03").date()) & (sf["bar_idx"] == 47))]
    g = gap[gap["session_date"] == pd.Timestamp("2023-07-03").date()]
    assert valid_anchor_count(g) == 1


def test_spot_custom_job_body():
    body = build_custom_job_body("d", "image", "n2-standard-16", ["--task=fit-sweep"])
    assert body["jobSpec"]["scheduling"]["strategy"] == "SPOT"
    assert body["jobSpec"]["workerPoolSpecs"][0]["machineSpec"]["machineType"] == "n2-standard-16"
