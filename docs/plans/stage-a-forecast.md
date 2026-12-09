# Plan: Stage A forecast (done — tag `stage-a-v0.1`)

Date: 2026-12-08 · Status: complete

Goal: prove, on about 500 synthetic accounts, that we can warn irregular earners about a
shortfall a week ahead, before asking 20 real people for their bank exports.

## Steps
1. Synthetic data: 5 personas (gig 30%, hourly 30%, freelance 15%, two jobs 10%,
   salaried 15%), 180 days, seed 42. Labels kept in separate files.
2. Cleaning: merchant normalization.
3. Recurring detection: weekly, biweekly or monthly cadence, judged by gap regularity and
   amount stability. Bank fees excluded.
4. Income profile: volatility measured on two-week sums.
5. Forecasts: repeat-last-week baseline, ETS, and a simulation (scheduled flows plus a
   weekday-aligned 7-day bootstrap of the rest, 500 paths) giving P10/P50/P90 and the chance
   of going below $0 within 7 and 14 days.
6. Backtest: a forecast every 7 days from day 60. Threshold chosen for maximum recall with at
   most 1 false alarm per user per month.
7. Weekly message that leads with the likely gap.
8. Bank CSV importer and a `run.py` CLI for a real participant (local only).

## Result (synthetic data)
| Model | Mean absolute error | Caught 7 days ahead | False alarms / user / month | P10–P90 coverage |
|---|---|---|---|---|
| Simulation | $291 | 95% | 0.72 | 0.81 |
| ETS | $595 | 73% | 0.93 | 0.78 |
| Repeat last week | $1,132 | 22% | 0.41 | 0.00 |

## Open issues
- P10–P90 coverage was 0.71, below the 80% target. Fix 1 raised it to 0.81 (false alarms
  went from 0.38 to 0.72). See `ml-forecast-range.md`.
- Error for freelancers is high ($814).
- The importer has not yet been tested on a real bank export.
