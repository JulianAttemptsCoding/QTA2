# Q0 Data Gate Report

Overall: **PASS**

Nothing here is investment advice.

## Checks

| Check | Status | Detail |
|---|---|---|
| alpaca_5min_feed_matrix_and_depth | PASS | at least one feed reaches 2023-01-03 with median session bars >= 70 |
| alpaca_daily_for_cs | PASS | daily OHLC depth available for Corwin-Schultz |
| alpaca_assets_enumeration | PASS | active tradable US equity assets enumerated |
| session_indexing_sanity | PASS | RTH bar_idx stays within 1..78 |

## 5-minute feed probe

Selected feed for downstream pulls: `sip`

| Feed | Status | Earliest | Latest | Rows | Sessions | Median bars/session | >=70 bars | Error |
|---|---|---:|---:|---:|---:|---:|---:|---|
| default | PASS | 2023-01-03 | 2023-01-10 | 1872 | 24 | 78.0 | 100.0% |  |
| iex | PASS | 2023-01-03 | 2023-01-10 | 1872 | 24 | 78.0 | 100.0% |  |
| sip | PASS | 2023-01-03 | 2023-01-10 | 1872 | 24 | 78.0 | 100.0% |  |

## Daily bars for cost model

- Status: PASS
- Rows: 3500
- Earliest date: 2023-01-03
- Latest date: 2026-06-30
- Error: 

## Assets enumeration

- Status: PASS
- Endpoint: https://paper-api.alpaca.markets/v2/assets
- Active tradable US equities on allowed exchanges: 11382
- Error: 
