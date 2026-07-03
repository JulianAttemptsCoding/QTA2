"""Universe rule (mechanical, frozen at gate Q1 — no discretion afterwards):

V-1 Candidates: Alpaca /v2/assets, status=active, tradable, class us_equity,
    exchange in {NYSE, NASDAQ, ARCA, AMEX}; exclude leveraged/inverse ETPs.
V-2 Liquidity rank: median daily dollar volume over the PRE-SAMPLE window
    2023-01-03 .. 2023-06-30 (daily bars). Rank descending.
V-3 Universe = top 18 common stocks + SPY + QQQ (SPY/QQQ are context/benchmark
    series, NOT traded). Ties broken alphabetically. Delistings during the sample
    stay in with returns while data exists.
V-4 Sample: in-sample 2023-07-03 .. 2025-06-30; holdout 2025-07-01 .. 2026-06-30,
    touched exactly once by q5_holdout_once.py.
"""
PRESAMPLE = ("2023-01-03", "2023-06-30")
IN_SAMPLE = ("2023-07-03", "2025-06-30")
HOLDOUT = ("2025-07-01", "2026-06-30")
N_STOCKS = 18
CONTEXT = ("SPY", "QQQ")
