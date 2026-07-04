# Shape-Transition Research Note

Status: exploratory branch design for `shape_transition_under100b`.

## Literature Read

- Lo, Mamaysky, and Wang formalize chart/technical pattern recognition as a statistical pattern-recognition problem, using automated smoothing/kernel regression rather than subjective visual labels. Their key lesson for this project is that shape labels must be mechanical and then evaluated by conditional forward-return distributions, not hand-interpreted after the fact. Source: [Foundations of Technical Analysis](https://www.cis.upenn.edu/~mkearns/teaching/cis700/lo.pdf).
- Matrix Profile work treats motifs, discords, and shapelets as scalable subsequence-search primitives. It supports the core "shape dictionary/index" idea, but also warns that full subsequence indexing is a compute problem and should be done with clear nearest-neighbor/state primitives. Source: [Matrix Profile I](https://www.cs.ucr.edu/~eamonn/PID4481997_extend_Matrix%20Profile_I.pdf).
- Shapelets are interpretable subsequences with class-discriminating power. That maps well to this repo's fitted-function symbols: the symbol sequence is an interpretable compression of the raw price path. Source: [Time Series Shapelets](https://www.cs.ucr.edu/~eamonn/shaplet.pdf).
- KNN time-series forecasting predicts from historical examples most similar to the current lag vector. The non-deep sequence library here is a categorical KNN/Markov cousin: match recent symbol states and aggregate forward returns. Source: [tsfknn vignette](https://cran.r-project.org/web/packages/tsfknn/vignettes/tsfknn.html).
- MIP can be used for interpretable shapelet decision trees, but that is a later-stage selection/constraint layer. It should not be mixed into the first falsification run because it increases trial count and compute burden. Source: [Optimal Shapelets Tree](https://www.sciencedirect.com/science/article/pii/S219244062400008X).
- Financial labels overlap in time, so ordinary random CV leaks. The experiment keeps point-in-time ordering, an embargo, and non-overlap scoring. Source: [Purged cross-validation overview](https://en.wikipedia.org/wiki/Purged_cross-validation).

## Revisions To The Raw Idea

1. Replace "LSTM weighing" with a finite-memory sequence model. State is `(anchor slot, last m fitted symbols, current fit-loss bin)`. This keeps the memory/persistence idea while avoiding deep learning.
2. Use progressive backoff. If an exact 3-symbol state is sparse, the model backs off to shorter suffixes and finally anchor-only history. Sparse states abstain.
3. Start at 5-minute bars, not 1-minute. The previous holdout showed costs overwhelm small intraday edges even at 5-minute resolution; 1-minute bars would likely amplify microstructure noise before the idea has evidence.
4. Use more symbols, but enforce the new size rule. The branch freezes a liquid under-100B candidate pool and excludes SPY/QQQ from trading; those ETFs remain context only.
5. Compare to an equal-initial-weight buy-and-hold pool over the same active tradables, not only SPY.
6. Treat this as exploratory. The completed Q0-Q5 holdout stays untouched; this branch produces a new, auditable backtest and should require a fresh pre-registered holdout before any production claim.

## Implemented Model

- Fit the existing function dictionary to each intraday window.
- Convert each fit into a symbol and a fit-loss bin.
- For each query row, estimate `p_up`, expected return, and effective sample count from prior matching states only.
- Weight historical matches by exponential recency.
- Enforce an embargo before the query day.
- Enter long/short only when effective count, directional probability, and expected-return thresholds all pass.
- Score net of the existing Corwin-Schultz spread/fee model with non-overlapping trades.

Heavy fit/backtest work is run by Vertex through `--task=shape-transition`.
