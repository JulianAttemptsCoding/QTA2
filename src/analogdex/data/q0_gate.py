"""Helpers for the Q0 data gate.

The network-facing script lives in scripts/q0_gate_data.py; these helpers are
kept pure so the gate's decision logic is unit-testable.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

REQUIRED_START = pd.Timestamp("2023-01-03").date()


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


def load_env_file(path: Path) -> dict[str, str]:
    """Parse simple KEY=VALUE lines without echoing secrets."""
    vals: dict[str, str] = {}
    if not path.exists():
        return vals
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        vals[key.strip()] = value.strip().strip('"').strip("'")
    return vals


def summarize_sessions(session_frame: pd.DataFrame) -> dict[str, Any]:
    if session_frame.empty:
        return {
            "rows": 0,
            "sessions": 0,
            "earliest_session": None,
            "latest_session": None,
            "min_bars": 0,
            "median_bars": 0.0,
            "max_bars": 0,
            "pct_ge_70": 0.0,
        }
    counts = session_frame.groupby(["ticker", "session_date"])["bar_idx"].nunique()
    return {
        "rows": int(len(session_frame)),
        "sessions": int(len(counts)),
        "earliest_session": min(session_frame["session_date"]),
        "latest_session": max(session_frame["session_date"]),
        "min_bars": int(counts.min()),
        "median_bars": float(counts.median()),
        "max_bars": int(counts.max()),
        "pct_ge_70": float((counts >= 70).mean()),
    }


def has_required_depth(earliest_session, required_start=REQUIRED_START) -> bool:
    if earliest_session is None:
        return False
    return pd.Timestamp(earliest_session).date() <= pd.Timestamp(required_start).date()


def choose_feed(feed_results: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Pick the deepest passing feed, preferring explicit SIP over IEX/default."""
    passing = [r for r in feed_results if r.get("passed")]
    if not passing:
        return None
    preference = {"sip": 0, "iex": 1, "default": 2}
    return sorted(
        passing,
        key=lambda r: (
            pd.Timestamp(r["earliest_session"]).date(),
            preference.get(str(r["feed"]), 9),
        ),
    )[0]


def render_report(
    checks: list[Check],
    feed_results: list[dict[str, Any]],
    daily_result: dict[str, Any],
    assets_result: dict[str, Any],
    selected_feed: str | None,
) -> str:
    status = "PASS" if all(c.passed for c in checks) else "FAIL"
    lines = [
        "# Q0 Data Gate Report",
        "",
        f"Overall: **{status}**",
        "",
        "Nothing here is investment advice.",
        "",
        "## Checks",
        "",
        "| Check | Status | Detail |",
        "|---|---|---|",
    ]
    for c in checks:
        lines.append(f"| {c.name} | {'PASS' if c.passed else 'FAIL'} | {c.detail} |")
    lines.extend([
        "",
        "## 5-minute feed probe",
        "",
        f"Selected feed for downstream pulls: `{selected_feed or 'none'}`",
        "",
        "| Feed | Status | Earliest | Latest | Rows | Sessions | Median bars/session | >=70 bars | Error |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ])
    for r in feed_results:
        lines.append(
            "| {feed} | {status} | {earliest} | {latest} | {rows} | {sessions} | "
            "{median:.1f} | {pct:.1%} | {error} |".format(
                feed=r.get("feed", ""),
                status="PASS" if r.get("passed") else "FAIL",
                earliest=r.get("earliest_session") or "",
                latest=r.get("latest_session") or "",
                rows=int(r.get("rows") or 0),
                sessions=int(r.get("sessions") or 0),
                median=float(r.get("median_bars") or 0.0),
                pct=float(r.get("pct_ge_70") or 0.0),
                error=str(r.get("error") or "").replace("|", "/"),
            )
        )
    lines.extend([
        "",
        "## Daily bars for cost model",
        "",
        f"- Status: {'PASS' if daily_result.get('passed') else 'FAIL'}",
        f"- Rows: {daily_result.get('rows', 0)}",
        f"- Earliest date: {daily_result.get('earliest_date') or ''}",
        f"- Latest date: {daily_result.get('latest_date') or ''}",
        f"- Error: {str(daily_result.get('error') or '').replace('|', '/')}",
        "",
        "## Assets enumeration",
        "",
        f"- Status: {'PASS' if assets_result.get('passed') else 'FAIL'}",
        f"- Endpoint: {assets_result.get('endpoint') or ''}",
        f"- Active tradable US equities on allowed exchanges: {assets_result.get('candidate_count', 0)}",
        f"- Error: {str(assets_result.get('error') or '').replace('|', '/')}",
        "",
    ])
    return "\n".join(lines)
