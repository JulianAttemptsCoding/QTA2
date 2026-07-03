# PLAN.md — AnalogDex (Idea 2 falsification study)

Status: Q0 NOT RUN. Nothing that touches market data may execute until
`scripts/q0_gate_data.py` passes and its report lands in docs/Q0_REPORT.md.
PROTOCOL.md §6 pass criteria are frozen; this plan only sequences the work.

## 0. Objective (30-second version)

Give the function-dictionary / analog-library idea its best legitimate shot —
liquid names, low-cost regime, well-posed dictionary, pooled library, transparent
weighting — inside a pre-registered harness that can only end two ways:
PROTOCOL-PASS (all four §6 criteria hold on the untouched holdout year → revive
the idea) or PARKED-CONFIRMED (any criterion fails → the idea stays parked, now
with evidence instead of argument). Both endings are successful completions.

## 1. Hard constraints

| ID  | Constraint | Consequence |
|-----|------------|-------------|
| K-1 | Heavy compute on Vertex AI (CPU only — this project needs NO GPU and NO LLM) | The two heavy steps (fit sweep, raw-shape kNN) run as spot CPU custom jobs; local machine = orchestration, snapshotting, statistics |
| K-2 | Free/public data only | Alpaca 5-min + daily bars; no TAQ; costs come from Corwin–Schultz, not quotes |
| K-3 | No technical novelty | Components: scipy least_squares, SAX-style symbolization, analog kNN, CS spreads, CPCV, DM, DSR — all standard |
| K-4 | Registered statistics only | Trials in docs/TRIALS.md before stats; §6 criteria immutable; placebo mandatory |
| K-5 | Budget ceiling $10 (expected < $3) | Cost per job logged; ceiling is a hard stop |

## 2. Phases and gates

### Q0 — Environment + data reality checks — est. <$0.5
- B-001 Local: `pip install -e ".[dev]"`; `pytest -q` (19/19); `make smoke`
  (planted-signal pipeline PASS — already green at commit time).
- B-002 Implement + run `scripts/q0_gate_data.py` with real keys →
  docs/Q0_REPORT.md: 5-min feed matrix and earliest date (need ≥ 2023-01-03),
  bars/session distribution, daily bars for CS, /v2/assets enumeration.
- B-003 GCP: verify gcloud auth/billing; Cloud Build the worker image
  (python:3.11-slim + this package) → Artifact Registry; one 5-minute probe job.
- **GATE Q0 (kill):** 5-min history shallower than 2023-01-03 on every feed ⇒
  shrink in-sample per F-2 addendum; if < 18 months in-sample possible ⇒ STOP.

### Q1 — Universe freeze + snapshots — est. $0 (local CPU)
- B-101 Universe per rules V-1..V-4 (presample dollar-volume ranking); write
  data/snapshots/universe.json; commit = freeze.
- B-102 Pull 5-min bars (in-sample + holdout + presample) and daily OHLC for all
  22 symbols; build session frames (`data/sessions.py`); SHA-256 every snapshot
  into SNAPSHOT_MANIFEST.json; upload to GCS.
- B-103 Leakage checks: (a) unit suite green (embargo + session-geometry tests);
  (b) spot-check 20 random anchor rows: every fwd_h stays inside the session.
- **GATE Q1:** universe frozen, snapshots hashed, checks pass.

### Q2 — Engine validation on real data — est. $0
- B-201 Label sanity on ONE in-sample month across all tickers: symbol
  distribution, 'none' rate, decision-entropy per (ticker, slot).
- **GATE Q2 (kill/warn):** 'none' > 30% ⇒ STOP (dictionary unusable on real
  data); single label > 70% ⇒ WARN + report (degenerate dictionary is itself a
  finding, F-3), continue.

### Q3 — Vertex fit sweep + kNN windows — est. $1–2
- B-301 `scripts/q3_fit_sweep.py` as a Vertex CPU job (n2-standard-16, spot),
  sharded by (ticker, quarter); each shard writes shard_i.parquet to GCS and is
  skipped if its output exists (resume-safe). Output: symbol/pen_loss/fwd_h per
  anchor for the FULL sample (fits are causal per-window, so precomputing the
  holdout rows leaks nothing; holdout STATISTICS remain untouched until Q5).
- B-302 kNN window matrix (z-normalized 36-vectors + fwd) as a second job
  (n2-standard-32, spot).
- **GATE Q3:** shard row-counts reconcile with session counts; manifest written.

### Q4 — CPCV in-sample evaluation — est. $0 (local)
- B-401 Confirm docs/TRIALS.md rows BEFORE stats (K-4).
- B-402 For each of 15 splits: train-split terciles → states → library →
  forecasts on test days → per-split IC, hit, gross/net Sharpe for all 9
  dictionary configs + kNN control + baselines; placebo alongside.
- B-403 Select winner = best median net Sharpe; write docs/Q4_CV_REPORT.md with
  full per-split distributions (the point of CPCV) and abstain rates (F-4).
- **GATE Q4:** report reproducible from snapshots; winner recorded in a commit.
  (No kill here: Q5 runs once regardless — a weak winner failing §6 IS the
  evidence this study exists to produce.)

### Q5 — One-shot holdout + verdict — est. $0 (local)
- B-501 `scripts/q5_holdout_once.py`: expanding point-in-time library (in-sample
  + realized holdout rows older than the 1-day embargo), frozen in-sample
  terciles; winner + all baselines + placebo; §6 criteria evaluated; SPY
  buy-and-hold benchmark from the same snapshots.
- B-502 docs/RESULTS.md (verdict, all four criteria, cost-attribution table
  gross vs net, placebo, per-ticker robustness) + repro gate: clean rerun of the
  stats scripts from GCS artifacts reproduces every number.
- **VERDICT:** PROTOCOL-PASS or PARKED-CONFIRMED (PROTOCOL §6).

## 3. Failure modes

| ID  | Failure | Mitigation |
|-----|---------|------------|
| F-1 | Session gaps/halts/half-days | sessions with <70 bars dropped whole; never forward-fill |
| F-2 | 5-min history shallower than planned | shrink in-sample start, keep the 12-month holdout, log addendum; STOP below 18 months |
| F-3 | Label degeneracy ('none' floods or one label dominates) | Q2 gate: kill at 'none'>30%; WARN+report at single-label>70% |
| F-4 | State sparsity → mass abstention | report abstain rates per config; NEVER lower MIN_EFF or P_ENTER post-hoc |
| F-5 | CS spread pathologies (negative/zero months) | truncation + 0.5 bp floor (code); megacap universe keeps the known thin-name downward bias irrelevant |
| F-6 | Spot job preemption | shard-file resume; relaunch is incremental |
| F-7 | Fit blow-ups / non-convergence | validity gate (status, cond(J)); counted and reported |
| F-8 | Survivorship | ranking uses presample data only; delistings retained while data exists |

## 4. Compute model (planning numbers)

Fit sweep: 22 symbols × ~756 sessions × 4 anchors ≈ 66.5k windows × 21 robust
fits ≈ 1.4M fits ≈ 2–3 CPU-hours ⇒ ~15 min wall on n2-standard-16 spot ≈ $0.10.
kNN control: ~66.5k queries × past-only refs × 36 dims, chunked numpy ≈ 1–2
CPU-hours ⇒ ~$0.10–0.30 on n2-standard-32 spot. Data: ~150 paginated Alpaca
requests. Everything else is local pandas. Total ≈ **$1–3**, ceiling $10.

## 5. Reproducibility

RunManifest (config SHA, snapshot hashes, seed, code commit) before every Vertex
job; shard outputs immutable; stats scripts are pure functions of snapshots +
shard parquets; docs/RESULTS.md numbers must survive a clean rerun (Q5 gate).
