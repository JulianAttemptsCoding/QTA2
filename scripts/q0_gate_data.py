"""GATE Q0 (data): run once with real keys; writes docs/Q0_REPORT.md. Checks:
1. Alpaca 5-min bars for SPY and 3 megacaps: which `feed` works on the free plan,
   earliest available date (must reach 2023-01-03), bars/day distribution (~78 RTH).
2. Alpaca daily bars (for Corwin-Schultz spreads) over the same range.
3. Alpaca /v2/assets enumerates active tradable US equities (universe rule V-1).
4. Clock/session sanity: bar timestamps map to bar_idx 1..78 (data/sessions.py).
Exit nonzero if any check fails: NOTHING downstream runs until Q0 = PASS.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from analogdex.data.alpaca_bars import _headers, iter_bars
from analogdex.data.q0_gate import (
    Check,
    REQUIRED_START,
    choose_feed,
    has_required_depth,
    load_env_file,
    render_report,
    summarize_sessions,
)
from analogdex.data.sessions import to_session_frame

PROBE_SYMBOLS = ["SPY", "AAPL", "MSFT", "NVDA"]
FEEDS = [None, "iex", "sip"]
PROBE_START = "2023-01-03T14:30:00Z"
PROBE_END = "2023-01-10T21:00:00Z"
DAILY_START = "2023-01-03T00:00:00Z"
DAILY_END = "2026-06-30T23:59:00Z"
ASSET_ENDPOINTS = [
    "https://paper-api.alpaca.markets/v2/assets",
    "https://api.alpaca.markets/v2/assets",
]
ALLOWED_EXCHANGES = {"NYSE", "NASDAQ", "ARCA", "AMEX"}


def _load_local_env() -> None:
    for key, value in load_env_file(Path(".env")).items():
        os.environ.setdefault(key, value)


def _short_error(exc: Exception) -> str:
    return str(exc).replace("\n", " ")[:240]


def probe_feed(feed: str | None) -> dict[str, Any]:
    label = feed or "default"
    try:
        rows = list(iter_bars(
            PROBE_SYMBOLS,
            start=PROBE_START,
            end=PROBE_END,
            timeframe="5Min",
            feed=feed,
        ))
        sf = to_session_frame(pd.DataFrame(rows)) if rows else pd.DataFrame()
        summary = summarize_sessions(sf)
        passed = (
            bool(rows)
            and has_required_depth(summary["earliest_session"], REQUIRED_START)
            and summary["median_bars"] >= 70
        )
        return {"feed": label, "passed": bool(passed), "error": "", **summary}
    except Exception as exc:
        return {"feed": label, "passed": False, "error": _short_error(exc)}


def probe_daily(feed: str | None) -> dict[str, Any]:
    try:
        rows = list(iter_bars(
            PROBE_SYMBOLS,
            start=DAILY_START,
            end=DAILY_END,
            timeframe="1Day",
            feed=feed if feed != "default" else None,
        ))
        if not rows:
            return {"passed": False, "rows": 0, "error": "no daily bars returned"}
        df = pd.DataFrame(rows)
        dates = pd.to_datetime(df["t"], utc=True).dt.date
        required_cols = {"h", "l", "c"}
        passed = (
            required_cols.issubset(df.columns)
            and min(dates) <= REQUIRED_START
            and len(df) >= len(PROBE_SYMBOLS) * 500
        )
        return {
            "passed": bool(passed),
            "rows": int(len(df)),
            "earliest_date": min(dates),
            "latest_date": max(dates),
            "error": "" if passed else "daily bars missing depth or OHLC columns",
        }
    except Exception as exc:
        return {"passed": False, "rows": 0, "error": _short_error(exc)}


def probe_assets() -> dict[str, Any]:
    params = {"status": "active", "asset_class": "us_equity"}
    last_error = ""
    for endpoint in ASSET_ENDPOINTS:
        try:
            resp = requests.get(endpoint, params=params, headers=_headers(), timeout=30)
            if resp.status_code in (401, 403):
                last_error = f"{endpoint} auth error {resp.status_code}"
                continue
            resp.raise_for_status()
            assets = resp.json()
            candidates = [
                a for a in assets
                if a.get("status") == "active"
                and a.get("tradable") is True
                and a.get("class") == "us_equity"
                and a.get("exchange") in ALLOWED_EXCHANGES
            ]
            return {
                "passed": len(candidates) >= 100,
                "endpoint": endpoint,
                "candidate_count": len(candidates),
                "error": "" if len(candidates) >= 100 else "too few candidates",
            }
        except Exception as exc:
            last_error = f"{endpoint}: {_short_error(exc)}"
    return {"passed": False, "endpoint": "", "candidate_count": 0, "error": last_error}


def main() -> int:
    _load_local_env()
    docs = Path("docs")
    docs.mkdir(exist_ok=True)

    feed_results = [probe_feed(feed) for feed in FEEDS]
    selected = choose_feed(feed_results)
    selected_feed = selected["feed"] if selected else None
    daily = probe_daily(selected_feed)
    assets = probe_assets()

    checks = [
        Check(
            "alpaca_5min_feed_matrix_and_depth",
            selected is not None,
            "at least one feed reaches 2023-01-03 with median session bars >= 70"
            if selected is not None else "no 5-minute feed passed depth/session checks",
        ),
        Check(
            "alpaca_daily_for_cs",
            bool(daily.get("passed")),
            "daily OHLC depth available for Corwin-Schultz"
            if daily.get("passed") else str(daily.get("error") or "daily bars failed"),
        ),
        Check(
            "alpaca_assets_enumeration",
            bool(assets.get("passed")),
            "active tradable US equity assets enumerated"
            if assets.get("passed") else str(assets.get("error") or "assets failed"),
        ),
        Check(
            "session_indexing_sanity",
            selected is not None and int(selected.get("max_bars") or 0) <= 78,
            "RTH bar_idx stays within 1..78"
            if selected is not None and int(selected.get("max_bars") or 0) <= 78
            else "session frame has no passing feed or too many RTH bars",
        ),
    ]
    report = render_report(checks, feed_results, daily, assets, selected_feed)
    (docs / "Q0_REPORT.md").write_text(report, encoding="utf-8")
    print(report)
    return 0 if all(c.passed for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
