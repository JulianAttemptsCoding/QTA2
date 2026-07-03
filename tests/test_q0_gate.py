from pathlib import Path

import pandas as pd

from analogdex.data.q0_gate import (
    Check,
    choose_feed,
    has_required_depth,
    load_env_file,
    render_report,
    summarize_sessions,
)


def test_load_env_file_without_echoing_values(tmp_path: Path):
    p = tmp_path / ".env"
    p.write_text("APCA_API_KEY_ID='abc'\n# nope\nAPCA_API_SECRET_KEY=def\n")
    vals = load_env_file(p)
    assert sorted(vals) == ["APCA_API_KEY_ID", "APCA_API_SECRET_KEY"]
    assert vals["APCA_API_KEY_ID"] == "abc"


def test_summarize_sessions_and_depth():
    rows = []
    for day in pd.to_datetime(["2023-01-03", "2023-01-04"]).date:
        for idx in range(1, 79):
            rows.append({"ticker": "AAA", "session_date": day, "bar_idx": idx})
    summary = summarize_sessions(pd.DataFrame(rows))
    assert summary["sessions"] == 2
    assert summary["median_bars"] == 78
    assert summary["pct_ge_70"] == 1.0
    assert has_required_depth(summary["earliest_session"])
    assert not has_required_depth(pd.Timestamp("2023-01-04").date())


def test_choose_feed_prefers_deep_sip():
    got = choose_feed([
        {"feed": "iex", "passed": True, "earliest_session": "2023-01-03"},
        {"feed": "sip", "passed": True, "earliest_session": "2023-01-03"},
        {"feed": "default", "passed": False, "earliest_session": None},
    ])
    assert got["feed"] == "sip"


def test_render_report_overall_status():
    report = render_report(
        [Check("x", True, "ok"), Check("y", False, "bad")],
        [],
        {"passed": True, "rows": 1},
        {"passed": False, "candidate_count": 0},
        None,
    )
    assert "Overall: **FAIL**" in report
    assert "| y | FAIL | bad |" in report
