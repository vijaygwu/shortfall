# Plan: the gate report and the Table A script (Stage A step 1a)

Date: 2026-12-09 · Status: done, pending review · Branch: `ml/gate-report`

Stage A's step 1a (stage-a-concierge-forecasts.md, section 9): the report that scores the
gate, and a committed script that makes Table A by the recipe in 7.3. All data synthetic.
It changes no forecast.

## Changes

1. **`eval/scenarios.py` gets the gate report.** It keeps `scenario_report` (the
   one-method table, used by the cushion trial) and adds `gate_report`:
   - **Flags:** `--seed` (repeatable), `--threshold` and `--reference population|scored`,
     plus `--n-accounts`, `--held-out`, `--jobs` and `--out`. Seeds are scored together,
     with accounts keyed `<seed>/<account>`. `--jobs` scores seeds in parallel, and a test
     shows that the results do not change. Pooled statistics come from
     `forecast/reference.py`'s population by default (standard config, seed 4242, 300
     accounts, the scored set's own dates). That module did not exist when the plan was
     written, and it builds the pool exactly as the recipe says.
   - **Methods:** all three. ETS is set at the simulation's false-alarm rate in each row,
     and repeat last week's mean error is shown.
   - **Every rate has its count and a 95% interval**, from 2,000 resamples of accounts
     with seed 20261208. A share behind fewer than 100 shortfalls prints "too few to
     judge" (ML-A3).
   - **Tables.** Table A by default: 13 rows on the five default income types, then
     control coverage by income type, the reliability table in 10 equal bins (ML-A5), and
     recurring-detection precision and recall at day 60. With `--held-out` the report adds
     Table B: all forecasts, tipped, seasonal, `cold_start` and `shock_cluster`, with
     reliability and detection over all accounts (7.5).
   - **Labels.** Every report opens with ML-S17's sentence and every seed's dataset id
     (ML-A1, CO-A2). Every table heading says "synthetic data", and the report states
     what was held out (ML-S15).
   - **Threshold.** With no `--threshold` given, the report still picks one on the
     control group, as before. Step 3 changes that default to `DEFAULT_THRESHOLD`.
2. **`ml/scripts/acceptance_table.py`** runs that report on the hard config with
   development seeds 1207 and 11–17, `DEFAULT_THRESHOLD`, the reference population and
   500 paths. Any other argument is passed through (`--jobs 8`, `--out`, `--held-out`).
   It takes 102 seconds with `--jobs 8`.
3. **Tests:** `ml/tests/test_gate_report.py` has 8 tests. They cover counts, rates and
   both baselines; ETS at the same rate; "too few to judge"; repeatable account
   resampling; Table A leaving out the held-out types; reliability bins; the labels and
   the held-out rule on a small two-seed run; and results that do not depend on `--jobs`.

## How it was judged

The done test is that the script reproduces Table A and control coverage by income type
(7.3) from `db47bf4`'s forecast code, with counts equal and rates to the printed digit.

- **On `db47bf4`'s saved forecasts** (the scratch backtests the plan's tables came from),
  the new table code gives every printed cell of Table A, Table B and control coverage by
  income type exactly. That covers accounts, forecasts, shortfalls, caught, share caught,
  interval, false alarms, coverage, mean error and both ETS columns.
- **On `main` today** (generator 1.2.0), `acceptance_table.py --held-out` gives the same
  counts in every row. Every rate matches to the printed digit except two coverages,
  which move in the third digit:

  | Row | Plan (`db47bf4`, unrounded) | Today |
  |---|---|---|
  | `pay_delay` coverage | 0.673 (0.67349) | 0.674 |
  | Seasonal coverage (Table B) | 0.660 (0.66050) | 0.661 |

  Both sit on the rounding line. Step 1b recorded the cause: the rename reorders detected
  streams, and with them the random draws, in 0.5–0.8% of forecast rows. Step 1b's notes
  listed the seasonal move but not `pay_delay`. Step 5 removes this dependence.
- **From now on, Table A is whatever this script prints on `main`.** Steps 5, 8, 9a and
  9b are judged against today's run: `pay_delay` coverage is 0.674.
- Table B was printed once for this check, at no new forecast: step 1a changes no
  forecast, and its numbers equal the plan's starting point. From here it is printed only
  after a step is accepted (7.5).
- **Also new:**
  - Reliability: the stated chance runs 3 to 17 points above what happened from 0.1 up.
    That matches 7.3's 17-point finding.
  - Detection precision is 0.989–0.994 and recall 0.999–1.000 on every development
    seed, against the 0.99 and 1.00 recorded in cross-ml-platform.md.
- Tests: 8 new; 196 pass.
