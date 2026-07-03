# FEASIBILITY.md — Data audit and compute/cost model

Everything marked (Q0) is a planning assumption that `scripts/q0_gate_data.py`
must confirm before any downstream step runs.

## 1. Data audit (free/public only — nothing new needed beyond APCA keys)

| Source | What we take | Status |
|---|---|---|
| Alpaca 5-min bars (free plan: real-time IEX + 15-min-delayed SIP) | RTH sessions for 22 symbols, 2023-01→2026-06. (Q0: feed matrix + earliest date; megacaps are dense on either feed.) | Primary |
| Alpaca daily OHLC | Corwin–Schultz monthly spread estimates per ticker | Costs |
| Alpaca /v2/assets | Mechanical universe enumeration (rule V-1) | Universe |
| NOT used | TAQ/quotes (paid), FRED (unneeded), SEC (unneeded), any LLM or GPU | — |

Volumes: ~1.3M 5-min bars ≈ ~150 paginated requests; ~20k daily bars. Raw pulls
and snapshots are gitignored and never redistributed.

## 2. Compute (Vertex AI, CPU spot only — project rule K-1)

| Step | Where | Size | Est. cost |
|---|---|---|---|
| Q3 fit sweep (1.4M robust fits) | n2-standard-16 spot, sharded ticker×quarter | ~15–25 min wall | ~$0.10 |
| Q3 raw-shape kNN control | n2-standard-32 spot, chunked numpy | ~30–60 min wall | ~$0.10–0.30 |
| Q0 probe + retries buffer | — | — | <$1 |
| CPCV + holdout statistics | local CPU (pandas on parquet) | minutes | $0 |
| **Total** | | | **≈ $1–3** (hard ceiling $10) |

Wall-clock for the whole study: one evening once keys and gcloud auth exist.

## 3. Why this is the idea's best legitimate shot

Megacap universe (spreads ~1–3 bp where CS is reliable), 5-min resolution (above
the bid-ask-bounce/reversal zone), well-posed bounded dictionary with calibrated
parsimony, pooled cross-ticker library (maximum occurrence counts), transparent
recency weighting, and a raw-shape kNN control so a null cannot be blamed on the
symbolization alone. If H1 fails here, weaker versions (5 thin tickers, 1-min,
tan/inverse labels, subjective weights) fail a fortiori.
