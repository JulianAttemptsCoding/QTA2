# Shape-Transition Results

Status: **exploratory falsification complete**.

## Run

- Branch experiment: `shape_transition_under100b`
- Snapshot: `shapeq_20260703T225454Z`
- Vertex job: `projects/987318647780/locations/us-central1/customJobs/748313328803119104`
- Output: `gs://project-c779f701-1a49-4a58-b54-analogdex/shape_transition/runs/shapeq_20260703T225454Z/backtest_20260704T022500Z`
- Compute policy: heavy symbol fitting/backtest ran on Vertex Spot CPU (`n2-standard-16`, 14 fit workers).
- Timeframe: 5-minute bars
- Backtest: 2024-07-01 to 2026-06-30, 501 sessions
- Pool: 32 active under-100B tradable symbols plus SPY/QQQ context
- Symbolized rows: 84,276
- Non-deep model trials: 32

## Verdict

The revised non-deep "function-shape sequence" idea is implementable and auditable, but this run does **not** support trading it.

The best sequence model was barely positive before costs and deeply negative after costs:

| model | net return | gross return | net Sharpe | IC | hit | trades |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Equal-weight buy-and-hold pool | 133.02% | 133.02% | 1.1686 | 0.0000 | 50.00% | 0 |
| Best sequence model | -67.09% | 0.87% | -13.3783 | -0.0116 | 49.81% | 3,150 |

Best sequence trial:
`seq_m2_h24_hl45_ne50_p57_edge10bp`

Best parameters:

- memory: 2 fitted symbols
- horizon: 24 bars
- recency half-life: 45 trading days
- minimum effective count: 50
- entry probability threshold: 0.57
- minimum expected edge: 10 bp

## Interpretation

The raw idea made sense as a research question: fit interpretable shape families, index their sequence history, and ask whether shape transitions persist. The implementation now does that without deep learning.

The backtest answer is harsh: the library does not discover directional persistence strong enough to survive trading costs. The best sequence model's gross return was only +0.87% over two years, with near-random hit rate and negative IC. The net loss is therefore not a sign flip problem; it is a weak-edge plus turnover problem.

## Return Plot

![Shape-transition cumulative return](figures/shape_transition_return_over_time.png)

CSV: `docs/figures/shape_transition_return_over_time.csv`

## Gross Return Without Fees

The best sequence model's no-fee gross return was only **+0.87%** over the full backtest. That confirms the core problem is not merely fee accounting: the gross edge is nearly flat before costs.

![Shape-transition gross cumulative return](figures/shape_transition_gross_return_over_time.png)

CSV: `docs/figures/shape_transition_gross_return_over_time.csv`

## QA

- Archived the pre-experiment repo state on `codex/shape-library-nondeep-research`.
- Kept Q0-Q5 registered results untouched.
- Implemented a finite-memory transition model, not an LSTM or neural net.
- Added point-in-time embargo, recency weighting, state backoff, non-overlap scoring, and equal-weight pool buy-and-hold comparator.
- Ran unit/regression suite: 48 passed.
- First serial Vertex run was cancelled after no progress beyond symbolization.
- Second Vertex run exposed a missing `day_ord` baseline comparator bug after completing model trials.
- Added a regression test for that bug, rebuilt the Vertex image, reran on Vertex, and completed successfully.

Nothing here is investment advice.
