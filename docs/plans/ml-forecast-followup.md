# Plan: fix 1 follow-up — honest measurement and live fixes

Date: 2026-12-08 · Status: done, pending review · Branch: `ml/forecast-followup`

Fix 1 (`ml-forecast-range.md`, PR #4) widened the forecast range. Two planning agents then
found that some of its numbers were measured in a way that flatters them, and found four
bugs in the live path. This plan fixes the measurement first, re-measures, then fixes the
bugs. All data is synthetic.

## Problems found (each checked against the code on `main` at `6fa6475`)

| # | Problem | Where | Effect |
|---|---|---|---|
| 1 | Forecasts dated before an account opens are scored | `eval/backtest.py` | About 14–16% of rows on the hard data are trivially perfect, which flatters coverage, error and false alarms |
| 2 | Late-opening accounts resample the weeks before they opened (empty weeks) as history | `forecast/simulate.py` (residual window starts at the first date in the whole set) | The range is too narrow for new accounts; the batch report disagrees with `run.py` |
| 3 | The batch report pools shocks and income drops over the accounts it scores; `run.py` pools over a separate reference population | `eval/backtest.py`, `run.py` | Fix 1's "cold start now passes" holds only with the first pool |
| 4 | The threshold scored (0.05, chosen on the control group) is not the threshold in use (0.5 in `run.py` and the demo) | `risk/shortfall.py`, `run.py`, demo `jobs.py` | The headline false-alarm and catch numbers describe a rule nobody runs |
| 5 | `run.py` crashes when the 8-week window holds no income | `income/model.py` (`income_profile` returns no row for that account) | Crash on about 2% of participant-weeks |
| 6 | Importing an overlapping export drops rows that posted late | `data/importers.py` (`merge_into` keeps only days outside the old range) | A refresh can lose transactions ($32 in one case) |
| 7 | `run.py` rebuilds the 300-account reference population on every call | `run.py` | About 5 s per forecast |

## Changes

1. **Score only open accounts.** The backtest drops rows whose forecast date is before the
   account's first transaction. Every downstream report inherits this.
2. **Draw history only from days the account was open.** `_block_draws` takes each
   account's first day; a drawn day before it moves forward by whole weeks, so weekday
   alignment is kept and only real days are used.
3. **One pool rule, measured both ways.** The backtest accepts a reference population for
   the pooled statistics and for the range calibration. The ablation reports both pools.
   Gate numbers use the reference pool (as `cross-ml-platform.md` decision 15 proposes);
   the demo keeps pooling over its own customers, which is what it really has.
4. **One alert threshold.** A single constant in `risk/shortfall.py` is used by `run.py`,
   the demo and the reports. Reports show numbers at that threshold as well as at the
   threshold the control group would choose. The value stays 0.5 until the founder decides
   (Stage A decision 3); the results below give what each choice costs.
5. **No income in the window** gives a zero-income profile row instead of a crash.
6. **Merge by row, not by day.** On overlapping days, a new export adds the rows the old
   history does not have, matched on date, amount and description (counted, so true
   duplicates survive).
7. **Cache the reference population** by forecast date in `run.py`.
8. **Correct `ml-forecast-range.md`** with the re-measured numbers.

## How it is judged

- Tests: each bug above gets a test that fails on `main` and passes here.
- Re-measure base and fix 1 on standard and hard data with both pools, at the in-use
  threshold and at the chosen one. Record in Results, including any claim that no longer
  holds.
- No look-ahead: existing tests still pass.

## Results

Measured with `ml/scripts/ablate_range.py --only base,A+B+D`. That's 300 simulations per
forecast. The reference population is 300 standard accounts on seed 4242, which no report
scores. Every number below uses the corrected measurement: forecasts dated before an
account opens are left out, and history comes only from open days. So "base" differs from
the numbers in `ml-forecast-range.md`.

### Overall

| Variant / pool | Coverage (std) | Error (std) | Coverage (hard) | Error (hard) |
|---|---|---|---|---|
| Base | 0.71 | $295 | 0.61 | $391 |
| Fix 1, pooled over scored accounts | 0.81 | $291 | 0.75 | $377 |
| **Fix 1, pooled over the reference** | **0.82** | **$292** | **0.74** | **$378** |

On standard data, fix 1 meets the 0.80 coverage target whichever pool is used. Error is
unchanged.

### Hard data by group, fix 1 with the reference pool

| Group | Coverage | Caught, threshold 0.05 | False alarms, 0.05 | Caught, threshold 0.5 |
|---|---|---|---|---|
| Control | 0.83 | 95% | 0.68 | 77% |
| cold_start | 0.35 | 53% | 0.43 | 33% |
| shock_cluster | 0.28 | 63% | 0.27 | 20% |
| job_loss | 0.42 | 97% | 0.50 | 65% |
| Seasonal persona | 0.70 | 87% | 0.29 | 39% |
| Tipped persona | 0.80 | 91% | 0.61 | 59% |

### Alert threshold (standard and hard data, reference pool)

| Threshold | Caught (std) | False alarms (std) | Worst income type, false alarms | Hard groups under 60% caught |
|---|---|---|---|---|
| 0.05 | 95% | 0.74 | hourly 1.00 | cold_start |
| **0.10** | **93%** | **0.38** | gig 0.51 | cold_start, shock_cluster |
| 0.20 | 91% | 0.25 | freelance 0.33 | cold_start, seasonal, shock_cluster |
| 0.30 | 89% | 0.19 | freelance 0.29 | cold_start, seasonal, shock_cluster |
| 0.50 (in use today) | 81% | 0.11 | freelance 0.17 | cold_start, seasonal, tipped, shock_cluster |

### What this changes

- **Cold start does not pass with the reference pool.** It is 53% at 0.05, below the 60%
  bar. The 60% in `ml-forecast-range.md` comes from pooling over the scored accounts: it
  is still 60% that way under the corrected measurement.
- **At 0.05, hourly accounts reach 1.00 false alarm per user per month**, exactly the cap.
  That threshold has no room left.
- **At 0.5, the threshold in use, fix 1 barely moves the catch rate.** The wider range
  doesn't raise the chance of going short past 0.5. Four hard groups fail at 0.5.
- **Recommendation: 0.10**, as Stage A's decision 3 also proposes with fix 1. It halves
  false alarms against 0.05 and keeps 93% caught. Only the two known failures stay under
  60%. The constant stays 0.5 until the founder decides.
- **Bugs fixed, with tests that fail on `main`:**
  - forecasts dated before an account opens are no longer scored;
  - history is drawn only from days an account was open;
  - no crash when the window holds no income;
  - late-posted rows are kept on import, matched within 3 days so a re-dated pending
    row isn't counted twice;
  - the reference population is cached, so a second `run.py` call for the same date takes
    0.4s, not 5.3s.
