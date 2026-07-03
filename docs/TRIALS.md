# TRIALS.md — Registered trial ledger (feeds DSR; frozen per PROTOCOL §7)

Rule: n_trials passed to `analogdex.evals.deflated_sharpe` = the row count below
(13). Rows were registered BEFORE any market-data statistics were computed. Never
delete rows; abandoned trials stay counted. The placebo (within-ticker symbol
shuffle) is a validity check and is NOT a row.

| #  | Trial                                   | k | h  | Status     |
|----|-----------------------------------------|---|----|------------|
| 1  | dictionary                              | 1 | 6  | registered |
| 2  | dictionary                              | 1 | 12 | registered |
| 3  | dictionary                              | 1 | 24 | registered |
| 4  | dictionary                              | 2 | 6  | registered |
| 5  | dictionary                              | 2 | 12 | registered |
| 6  | dictionary                              | 2 | 24 | registered |
| 7  | dictionary                              | 3 | 6  | registered |
| 8  | dictionary                              | 3 | 12 | registered |
| 9  | dictionary                              | 3 | 24 | registered |
| 10 | raw-shape kNN control (k=50)            | — | 12 | registered |
| 11 | momentum baseline                       | — | *  | registered |
| 12 | AR(1) baseline                          | — | *  | registered |
| 13 | HKS same-slot periodicity baseline      | — | *  | registered |

(* = evaluated at the CV-selected winner's h for the DM comparisons.)
