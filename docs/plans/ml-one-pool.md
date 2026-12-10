# Plan: one pool, one calibration, the same draws on both roads (Stage A step 9a)

Date: 2026-12-09 · Status: done, pending review · Branch: `ml/one-pool`

Stage A's step 9a (stage-a-concierge-forecasts.md, section 10, finding 12 and T5d's line).
All data synthetic.

## Changes

1. **One reference population, defined once.** `ml/configs/synth_reference.yaml`: the
   standard config's income types and spending, 300 accounts, seed 4242, from 2026-06-01
   for 180 days, no scenarios. `forecast/reference.py` builds it once per process and
   reads it only up to each forecast date. Its dataset id is `reference_id()`.
2. **Its statistics and calibration are worked out once per forecast date and cached.**
   `reference_pool(as_of)` (recurring detection, shock rate and sizes, income drops) and
   `reference_scale(as_of)` (the range calibration). The calibration's four past
   forecasts take their pools from the same cache (`fit_range_scale(pools=...)`), which
   gives the same numbers as before, to the bit. `reference_for` and `preload` hand one
   date's results to another process.
3. **`run.py` and the report both read it, at the same numbers.** Both draw
   `FORECAST_SIMS` = 1,000 paths with `FORECAST_SEED` = 0 at every date: step 5 keys each
   account's streams by the date already, so the old seed-plus-date-index is not needed.
   The calibration uses 500 paths and seed 0 on both roads. `run_backtest(reference=
   "shared")` is the report's road. The report's `--reference scored` option is gone: it
   no longer pools over the accounts it scores. `run.py` no longer builds a population of
   its own.
4. **The batch runs in chunks of 1,000 accounts.** With a shared pool an account's
   forecast depends only on its own data and streams, so chunks change nothing but peak
   memory.
5. **The report splits work across processes by forecast date.** `--jobs N` first works
   out the pool and calibration for every forecast date in parallel and hands them to
   every worker. With fewer seeds than jobs, each seed's forecast dates are split
   (`run_backtest(part=(k, n))`), and each worker generates the seed itself. Rows come
   back in one fixed order, so results do not depend on `--jobs` or the chunk size.
6. **The pool's dataset id** is printed in the report's header and in every `run.py`
   record ("Pooled over the reference population ...").
7. `cushion_trial.py` uses the shared road; `ablate_range.py` reads the one population.

### One change to a decision as recorded

Decision 4(b) was decided as "the set's own dates", and built with `run.py` passing the
participant's own first and last transaction dates. Then a late opener's pool starts on
the day it opened, not on the set's first day, and its forecast cannot equal the batch
row. This step fixes the reference's dates in its config instead: 2026-06-01 for 180 days,
which are the dates of every set made from `synth_hard.yaml` and the gate config. Its
first 180 days are what the report used before, so the report's pool is unchanged.

The cost: `run.py` refuses a forecast date outside 2026-06-01 to 2026-11-27, with a
message naming the reference's dates. Every Stage A participant is drawn from a set with
those dates. A set with other dates needs a reference config with its dates.

## Tests

`ml/tests/test_one_pool.py`, 3 tests. 60 accounts from the hard config (seed 21: late
openers, every scenario, held-out types), each written to its own participant folder.
The batch road scores 3 forecast dates in chunks of 25. For each of the batch rows,
`run.py`'s forecast of that participant on that date gives the same 7- and 14-day
chances exactly, and its P10, P50 and P90 give the row's mean error and coverage. A record
names the reference.

`ml/tests/test_reference.py` is rewritten for the one population: its config matches the
standard mix and the scored dates, and the written-out fallback equals it; it is built
once; dates outside it are refused; the pool and calibration are cached per date; cached
pools give the same calibration as before; `run.py` asks for the forecast date's pool.
`test_gate_report.py`: two seeds give the same rows with 1 or 2 jobs and chunks of 4,
and one seed split across 3 processes gives the same rows as one.

206 tests pass, in 2¼ minutes locally against 40 seconds before: the tests now build the
reference calibration for about 20 dates.

## Done when

| Line | Target | Measured |
|---|---|---|
| A saved `run.py` record equals the batch row | 60 accounts, 3 dates | Equal, 60 accounts and 3 dates (`test_one_pool.py`) |
| The report at 12,000 accounts | Under 30 minutes | 5 minutes 27 seconds: one seed (11, a development seed), 12,000 accounts, 162,732 forecasts per method, `--jobs 8`, Table A only |
| A `run.py` forecast after the first of a date | Under 0.1 seconds | 0.014 seconds (median of 39, two dates; the slowest 0.025). The first of a date: 3–6 seconds |

Memory at gate size: the parent process peaked at 4.4 GB, and all Python processes
together at about 29 GB (sampled every 10 seconds). Each worker generates and holds the
whole 12,000-account set, about 3.5 GB, so memory grows with `--jobs`: the plan's 5 GB is
one process's peak. On a laptop with less memory, `--jobs 4` should take about half the
memory and about twice the time (not measured). Both roads stay at 1,000 paths: the
fallback to 500 is not needed.

## Table A before and after (synthetic data)

`ml/scripts/acceptance_table.py --jobs 8`: before is step 5's merged result (`a059c3b`,
500 paths, the seed moving with each date), after is this branch (1,000 paths, seed 0
at every date). Same accounts, forecasts and shortfalls in every row. The run takes 76
seconds, against 102 before.

| Group | Caught, before → after | Share caught | False alarms / user / month | P10–P90 coverage | Mean error | ETS caught at the same rate |
|---|---|---|---|---|---|---|
| All five types | 2,998 → 3,000 of 3,489 | 85.9% → 86.0% | 0.41 → 0.40 | 0.732 → 0.736 | $393 → $393 | 50.0% → 49.8% |
| Control | 515 → 514 of 544 | 94.7% → 94.5% | 0.40 → 0.39 | 0.817 → 0.821 | $315 → $316 | 50.9% → 50.9% |
| Gig | 918 → 919 of 1,065 | 86.2% → 86.3% | 0.45 → 0.45 | 0.743 → 0.745 | $287 → $287 | 56.1% → 56.1% |
| Hourly | 1,263 → 1,262 of 1,460 | 86.5% → 86.4% | 0.56 → 0.55 | 0.725 → 0.729 | $335 → $335 | 47.9% → 47.2% |
| Freelance | 342 → 342 of 377 | 90.7% → 90.7% | 0.32 → 0.32 | 0.715 → 0.719 | $816 → $815 | 62.3% → 62.9% |
| Two jobs | 282 → 284 of 342 | 82.5% → 83.0% | 0.49 → 0.47 | 0.756 → 0.759 | $279 → $279 | 37.7% → 37.1% |
| Salaried | 193 → 193 of 245 | 78.8% → 78.8% | 0.15 → 0.14 | 0.729 → 0.731 | $414 → $414 | 38.8% → 38.0% |
| `income_drop` | 246 → 246 of 284 | 86.6% → 86.6% | 0.44 → 0.43 | 0.661 → 0.662 | $459 → $459 | 51.8% → 50.7% |
| `job_loss` | 277 → 278 of 352 | 78.7% → 79.0% | 0.37 → 0.36 | 0.397 → 0.400 | $677 → $677 | 58.8% → 58.5% |
| `pay_delay` | 287 → 286 of 349 | 82.2% → 81.9% | 0.43 → 0.41 | 0.676 → 0.679 | $402 → $402 | 55.3% → 54.7% |
| `rent_increase` | 391 → 392 of 460 | 85.0% → 85.2% | 0.35 → 0.36 | 0.706 → 0.709 | $416 → $415 | 49.8% → 49.8% |
| `new_bill` | 402 → 405 of 486 | 82.7% → 83.3% | 0.43 → 0.42 | 0.686 → 0.689 | $423 → $423 | 55.6% → 55.3% |
| `bnpl` | 244 → 244 of 283 | 86.2% → 86.2% | 0.38 → 0.38 | 0.711 → 0.714 | $407 → $407 | 54.1% → 54.4% |

Control coverage by income type, before → after: gig 0.837 → 0.841, hourly 0.812 →
0.817, freelance 0.766 → 0.770 (0.770005; interval 0.752–0.787), two jobs 0.834 →
0.834, salaried 0.826 → 0.831.

**For acceptance on Table A** (7.5; the founder records it):

- T1: 13 of 13. The lowest is `job_loss`, 79.0%; the most false alarms are hourly's 0.55.
- T2 fails only after a job loss, as before: mean error $677 against ETS's $631.
- T3: control coverage 0.821, in the 0.75–0.85 band.
- T4a: freelance control coverage 0.770, in the band.

Every change is inside its row's interval: more paths and a fixed seed move the numbers
by noise. Coverage rises in all 13 rows, by 0.001 to 0.004. Freelance control coverage
reaches step 9b's line of 0.77 by 0.000005, which is no margin: whether 9b still runs is
for the founder. Table B is not printed: 7.5 allows that only after the acceptance.
