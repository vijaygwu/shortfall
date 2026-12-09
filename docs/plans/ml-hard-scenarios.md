# Plan: harder synthetic scenarios for the generator

Date: 2026-12-08 · Status: steps 1–4 done (branch `ml/scenarios`)

All users are synthetic ([decision 0003](../decisions/0003-synthetic-users-only.md)), so
the generator is the only stand-in for real life. Today's 5 personas are steady: the
forecast catches 93% of shortfalls on them. This adds the situations that break
forecasts for irregular earners, and a report that scores the forecast on each one.

## What gets added

**Scenarios**: events applied to an account partway through its history, each labelled
with its type, start date and end date:

| Scenario | What happens | Why it is hard |
|---|---|---|
| `income_drop` | All income falls to 30–70% for 3–8 weeks (hours cut, slow season) | History says income is higher than it now is |
| `job_loss` | The main income stream stops; in 60% of cases a new one starts 2–5 weeks later on a different day and amount | Recurring pay that the forecast counts on never arrives |
| `pay_delay` | 2–4 paychecks arrive 1–4 days late | Bills land before pay |
| `rent_increase` | Rent rises 8–15% from a month onward | A known bill is now bigger than its history |
| `new_bill` | A new monthly bill starts (car loan or medical payment plan) | No history to learn it from |
| `bnpl` | A buy-now-pay-later plan: 4 payments, 2 weeks apart | Short-lived recurring outflow |
| `shock_cluster` | 2–4 unexpected expenses within 10 days | Worse than the independent daily shocks the bootstrap has seen |
| `cold_start` | The account opens 25–55 days before the end, so there is little history | Too little data to find recurring pay |

**Held-out personas**: added to the generator but kept out of the default mix:

| Persona | Income |
|---|---|
| `tipped` | Small payroll every two weeks plus cash tip deposits, heavier on weekends |
| `seasonal` | Hourly pay whose hours follow the calendar: full in summer, 40% in winter |

**Defaults unchanged**: with no scenarios configured, `generate()` produces exactly the
same data as before. Stage A's numbers, the demo and every existing test stay as they are.

## Evaluation

- **New config:** `ml/configs/synth_hard.yaml` turns on every scenario and both held-out personas.
- **New report:** `shortfall_ml.eval.scenarios` runs the backtest on that config and scores each scenario and each persona separately, over the forecast dates the event affects:
  - shortfalls caught 7 days ahead
  - false alarms per user per month
  - P10–P90 coverage
  - mean error
- **Comparison:** an unaffected control group, from the same run, sits alongside the scenario results.
- **Gate check:** the report says which scenarios meet the Stage A bar (at least 60% caught, at most 1 false alarm per user per month) and which don't.

## Build steps

1. Scenario framework, the 8 scenarios and their labels, plus tests: determinism, defaults unchanged, labels match the data.
2. The two held-out personas, plus tests.
3. The hard config and the scenario report, plus tests.
4. Run the report and record the results here, including where the forecast fails.
5. PR (asks first).

Fixing the failures the report finds (forecast range coverage, freelance error, job loss)
is the next piece of work. It is planned once the numbers are in.

## Limitation

Every scenario is our guess at what irregular income looks like. A forecast that handles
them handles the generator, nothing more. There are no real users to check against, so
the generator has to keep getting harder rather than more "realistic".

## Results

Run on 2026-12-08: `python -m shortfall_ml.eval.scenarios --config ml/configs/synth_hard.yaml`
(500 accounts, 8,000 forecasts, 14 seconds).

Method `simulation`, alert threshold 0.05 (chosen on the control group). Bar: at least 60% of shortfalls caught 7 days ahead, at most 1 false alarm per user per month.

| Group | accounts | forecasts | shortfalls | recall_7d | false_alarms_per_user_month | p10_p90_coverage | mae_$ | meets_bar |
|---|---|---|---|---|---|---|---|---|
| control | 50 | 800 | 44 | 93% | 0.25 | 0.71 | $289 | yes |
| bnpl | 108 | 694 | 43 | 93% | 0.49 | 0.65 | $342 | yes |
| cold_start | 90 | 358 | 15 | 20% | 0.41 | 0.42 | $575 | **no** |
| income_drop | 113 | 669 | 56 | 84% | 0.46 | 0.54 | $403 | yes |
| job_loss | 93 | 506 | 37 | 81% | 0.25 | 0.45 | $528 | yes |
| new_bill | 98 | 918 | 70 | 83% | 0.44 | 0.62 | $371 | yes |
| pay_delay | 110 | 878 | 48 | 85% | 0.41 | 0.64 | $329 | yes |
| persona:seasonal | 46 | 736 | 24 | 67% | 0.22 | 0.50 | $348 | yes |
| persona:tipped | 51 | 816 | 45 | 80% | 0.38 | 0.73 | $292 | yes |
| rent_increase | 126 | 1219 | 95 | 87% | 0.37 | 0.65 | $361 | yes |
| shock_cluster | 95 | 199 | 47 | 49% | 0.17 | 0.40 | $997 | **no** |

**What the numbers say**

- **The control group matches Stage A:** 93% caught, with coverage of 0.71. The harder
  scenarios therefore measure the scenarios, not a change in the forecast.
- **Two scenarios fail the bar:**
  - **Cold start: 20% caught.** With under two months of history, the forecast can't find
    recurring pay or bills.
  - **Clusters of unexpected expenses: 49% caught.** Part of that is a hard limit: nothing
    in the history predicts a tow or an ER visit, so only accounts already near $0 can be
    caught. The fix is less recall and more warning about thin cushions.
- **Every scenario passes the catch-rate bar except those two.** That includes job loss
  (81%), income drop (84%) and the two held-out personas. Seasonal workers are closest to
  failing, at 67%.
- **The P10–P90 range is the broad weakness.** It covers 0.71 of outcomes on ordinary
  accounts, and only 0.40–0.65 when something changes. The range is built from the last 8
  weeks, so it assumes the next two weeks look like them. Error rises accordingly: $289 for
  the control group, $528 after a job loss, $997 after an expense cluster.

**Next, in order:**
1. Widen the range when it is uncertain. That means drawing on more history and on shocks
   seen across all accounts, and widening for short or changing histories.
2. A cold-start fallback: priors pooled from similar synthetic accounts until about 45 days
   of history exist.
3. A low-cushion warning, for the shortfalls nobody can forecast.

Each fix is re-scored with this report.
