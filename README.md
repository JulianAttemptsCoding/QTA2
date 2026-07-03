# AnalogDex

**A pre-registered, cost-aware falsification study of a classic idea:** label each
3-hour intraday window by which parametric curve (linear, exponential, sigmoid,
power, sine, ReLU-hinge) fits it best, keep the label + fit-quality history as a
symbol sequence, and forecast the next 30–120 minutes by analogy to every past
occurrence of the same state — point-in-time, recency-weighted, pooled across 20
liquid US stocks. Four pass criteria (IC, Diebold–Mariano vs momentum and AR(1),
Deflated Sharpe ≥ 0.95 at 13 registered trials, net return ≥ SPY buy-and-hold)
were frozen in PROTOCOL.md before any market data is touched and are evaluated
exactly once on an untouched holdout year. Expected outcome: **null** — and the
harness is built so a null is decisive evidence (PARKED-CONFIRMED), not a shrug.
Nothing here is investment advice.

## Status — gates

| Gate | Meaning | Status |
|---|---|---|
| Q0 | Data + environment reality checks | **NOT RUN — blocks everything** |
| Q1 | Universe frozen + snapshots hashed + leakage checks | not started |
| Q2 | Engine validated (synthetic smoke + real-label sanity) | **synthetic smoke PASS** |
| Q3 | Vertex CPU fit sweep + kNN windows | not started |
| Q4 | CPCV in-sample evaluation, winner selected | not started |
| Q5 | One-shot holdout → verdict | not started |

Local: `pytest` 19/19 passing. `make smoke` PASS (planted sigmoid-label fraction
0.82; analog forecasts hit-rate 1.00 on the planted regularity; placebo inert).

## Quickstart

```bash
conda env create -f environment.yml && conda activate analogdex
pip install -e ".[dev]"
make test          # 19 unit tests, no network
make smoke         # end-to-end synthetic pipeline (~1 min, ~9k robust fits)
cp .env.example .env   # add Alpaca keys + GCP project
make gate-data     # GATE Q0 (intentionally failing until implemented with real keys)
```

## Repo map

```
PROTOCOL.md          the pre-registration: hypothesis, rules, 4 PASS criteria, amendments  ← start here
PLAN.md              phases Q0–Q5, gates, kill criteria, failure modes, compute model
FEASIBILITY.md       data audit + cost table (≈$1–3 on Vertex CPU spot)
SOURCES.md           annotated bibliography
QC_AUDIT.md          10-pass audit of this design
docs/TRIALS.md       frozen 13-row trial registry (feeds Deflated Sharpe)
configs/             registered constants (dictionary, evaluation, universe)
src/analogdex/
  funcs.py           7 bounded families; merged label space; parsimony constants
  fitting.py         robust multi-start Huber fits + validity gates
  symbols.py         same-session windows, hourly anchors, terciles
  library.py         point-in-time pooled analog library, recency weights, abstention
  baselines.py       momentum, AR(1), HKS periodicity, raw-shape kNN, placebo
  costs.py           Corwin–Schultz monthly half-spreads + fees + floor
  cv.py              combinatorial purged CV (6 groups, 15 splits, embargo)
  evals.py           IC / DM / Deflated Sharpe (ported from a tested module) + block bootstrap
  data/, infra/      Alpaca loaders, session indexing, universe rules, manifests, Vertex launcher
scripts/             gate Q0, synthetic smoke (Q2), pipeline entry points
tests/               19 unit tests
```

## Honest expectations

The adjacent literature — technical-pattern conditioning, symbolic/k-NN analog
forecasting — finds informational content at best and net profitability
essentially never once costs and multiple testing are handled. This study exists
to convert that prior into a registered, reproducible verdict for this specific
formulation, with controls (raw-shape kNN, HKS periodicity, placebo) that make
either outcome attributable.
