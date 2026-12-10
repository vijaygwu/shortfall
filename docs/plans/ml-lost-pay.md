# Plan: the lost-pay rule (Stage A step 8)

Date: 2026-12-10 · Status: done, pending review and acceptance · Branch: `ml/lost-pay`, based on `ml/one-pool` (#14)

Stage A's step 8 (stage-a-concierge-forecasts.md, section 10). All data synthetic.

## Change

`recurring/detect.py`, `scheduled_flows`: a pay stream (kind `income`) that is overdue
by more than one period plus its tolerance is not scheduled. That is two paydays in a
row without it, as after a job loss. Before, the forecast skipped the missed payday and
kept scheduling the next ones, so after a job loss it went on expecting pay that never
came. Bills keep their schedule however late. Pay that is on time, or late by one
tolerance or less, is unchanged.

| Cadence | Period | Tolerance | Stops when overdue by more than |
|---|---|---|---|
| Weekly | 7 days | 1 day | 8 days |
| Biweekly | 14 days | 2 days | 16 days |
| Monthly | 30 days | 4 days | 34 days |

The rule was tried once, as the plan wrote it, with no tuning.

## Tests

`ml/tests/test_lost_pay.py`, 5 tests: for each cadence, pay overdue by exactly one period
plus its tolerance is still scheduled, and one day later it is not. A bill 60 days late
is still scheduled. Pay that is on time, or slightly late, keeps its dates. 160 ML tests
pass in the repo's `test` container; the demo's 51 pass locally.

## Table A before and after (synthetic data)

`ml/scripts/acceptance_table.py --jobs 8`, before is step 9a's branch (#14), after is this
branch. Same accounts, forecasts and shortfalls in every row.

| Group | Caught, before → after | Share caught | False alarms / user / month | P10–P90 coverage | Mean error | ETS: mean error |
|---|---|---|---|---|---|---|
| All five types | 3,000 → 3,003 of 3,489 | 86.0% → 86.1% | 0.40 → 0.41 | 0.736 → 0.744 | $393 → $382 | $648 |
| Control | 514 → 514 of 544 | 94.5% → 94.5% | 0.39 → 0.39 | 0.821 → 0.821 | $316 → $315 | $614 |
| Gig | 919 → 920 of 1,065 | 86.3% → 86.4% | 0.45 → 0.45 | 0.745 → 0.758 | $287 → $276 | $467 |
| Hourly | 1,262 → 1,262 of 1,460 | 86.4% → 86.4% | 0.55 → 0.55 | 0.729 → 0.736 | $335 → $324 | $589 |
| Freelance | 342 → 343 of 377 | 90.7% → 91.0% | 0.32 → 0.32 | 0.719 → 0.722 | $815 → $811 | $983 |
| Two jobs | 284 → 284 of 342 | 83.0% → 83.0% | 0.47 → 0.47 | 0.759 → 0.764 | $279 → $274 | $510 |
| Salaried | 193 → 194 of 245 | 78.8% → 79.2% | 0.14 → 0.15 | 0.731 → 0.739 | $414 → $396 | $911 |
| `income_drop` | 246 → 246 of 284 | 86.6% → 86.6% | 0.43 → 0.43 | 0.662 → 0.671 | $459 → $446 | $567 |
| **`job_loss`** | 278 → 280 of 352 | 79.0% → 79.5% | 0.36 → 0.39 | 0.400 → **0.520** | **$677 → $520** | **$631** |
| `pay_delay` | 286 → 288 of 349 | 81.9% → 82.5% | 0.41 → 0.42 | 0.679 → 0.680 | $402 → $403 | $626 |
| `rent_increase` | 392 → 394 of 460 | 85.2% → 85.7% | 0.36 → 0.36 | 0.709 → 0.718 | $415 → $403 | $666 |
| `new_bill` | 405 → 406 of 486 | 83.3% → 83.5% | 0.42 → 0.43 | 0.689 → 0.700 | $423 → $407 | $669 |
| `bnpl` | 244 → 244 of 283 | 86.2% → 86.2% | 0.38 → 0.39 | 0.714 → 0.725 | $407 → $399 | $650 |

Control coverage by income type, before → after: gig 0.841 → 0.841, hourly 0.817 →
0.817, freelance 0.770 → 0.773 (interval 0.756–0.789), two jobs 0.834 → 0.834, salaried
0.831 → 0.831.

**Done when, and for acceptance on Table A** (7.5; the founder records it):

- Mean error after a job loss is $520, below ETS's $631: **T2 now passes in 13 of 13**
  rows. Before, it failed only there.
- No row that passed T1 or T2 fails: T1 13 of 13 (lowest salaried, 79.2%; most false
  alarms hourly's 0.55). ETS catches fewer in every row at the simulation's rate.
- T3: control coverage 0.821. T4a: freelance control coverage 0.773.

Mean error falls in 11 of 13 rows, and `pay_delay` moves by $1. Coverage after a job
loss rises from 0.40 to 0.52. False alarms after a job loss rise from 0.36 to 0.39 per
user per month, still under the cap. The rule should not touch a pay delay that is
shorter than a period plus tolerance, and `pay_delay` barely moves. Table B is not
printed: 7.5 allows that only after the acceptance.
