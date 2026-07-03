"""GATE Q0 (data): run once with real keys; writes docs/Q0_REPORT.md. Checks:
1. Alpaca 5-min bars for SPY and 3 megacaps: which `feed` works on the free plan,
   earliest available date (need >= 2023-01-03), bars/day distribution (~78 RTH).
2. Alpaca daily bars (for Corwin-Schultz spreads) over the same range.
3. Alpaca /v2/assets enumerates active tradable US equities (universe rule V-1).
4. Clock/session sanity: bar timestamps map to bar_idx 1..78 (data/sessions.py).
Exit nonzero if any check fails: NOTHING downstream runs until Q0 = PASS.
"""
import sys

CHECKS = ["alpaca_5min_feed_matrix_and_depth", "alpaca_daily_for_cs",
          "alpaca_assets_enumeration", "session_indexing_sanity"]

if __name__ == "__main__":
    print("Implement checks in order; each writes PASS/FAIL to docs/Q0_REPORT.md:")
    for c in CHECKS:
        print(" -", c)
    sys.exit(1)  # intentionally failing until implemented + run with real keys
