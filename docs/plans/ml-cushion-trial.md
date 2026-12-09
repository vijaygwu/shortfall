# Plan: low-cushion warning trial (fix 3)

Date: 2026-12-09 · Status: done, pending review · Branch: `ml/cushion-trial`

Fix 3 in `ml-hard-scenarios.md` proposed a warning about thin cushions, for shortfalls no
forecast can see coming: a tow or an ER bill. The Stage A plan leaves it to Stage B (row 2,
and its cushion line in 7.7) unless decision 2 gates expense clusters in Stage A. Its cost
figure, 11 to 15 extra false alarms per extra shortfall caught, was an estimate from before
fix 1. This trial measures it on `main` (`2d97ffb`). All data synthetic.

## The rule

`risk/cushion.py`: warn when today's balance is under `weeks` of the account's usual
spending (its outflow over the last 28 days, read only up to the forecast date). It adds to
the forecast's warning (7-day chance at or above 0.10) and never removes one. It is off:
nothing in `run.py`, the demo or the batch report calls it.

## How it was measured

`ml/scripts/cushion_trial.py --standard --seeds 1207,11,12,13,14,15,16,17`: one backtest per
set with fix 1's defaults, 500 paths, the shared reference population over the set's own
dates and the 0.10 threshold; then each rule folded into the warnings. The baseline matches
the Stage A plan: 3,970 shortfalls on the 8 hard sets, expense clusters 41.7% caught, cold
start 41.3%.

## Results

Eight hard development sets, pooled (group rates are the mean over the 8 sets; control
false alarms are per user per month):

| Cushion rule | Shortfalls caught | Extra caught | Extra false alarms | False alarms per extra catch | Control false alarms (worst set) | Expense clusters caught (range) | Cold start caught |
|---|---|---|---|---|---|---|---|
| None (today) | 84.6% | — | — | — | 0.40 (0.52) | 41.7% (32–57%) | 41.3% |
| Under 0.25 weeks | 85.4% | 34 | 381 | 11.2 | 0.45 (0.60) | 42.6% | 42.3% |
| Under 0.5 weeks | 86.4% | 72 | 977 | 13.6 | 0.52 (0.70) | 43.9% | 44.3% |
| Under 0.75 weeks | 87.5% | 117 | 1,884 | 16.1 | 0.62 (0.82) | 46.8% | 47.0% |
| Under 1 week | 89.1% | 178 | 3,174 | 17.8 | 0.76 (0.95) | 52.1% | 50.7% |
| Under 1.5 weeks | 91.8% | 288 | 6,336 | 22.0 | 1.09 (1.33) | 63.0% (50–69%) | 55.2% |

On the standard set the cost is higher: 36 to 63 false alarms per extra catch, because
ordinary accounts with thin cushions mostly recover.

## What it says

- **The estimate holds, and gets worse with size.** Each extra shortfall caught costs 11
  false alarms at the smallest rule and 22 at the largest.
- **No rule brings expense clusters to the 60% bar inside the false-alarm budget.** The
  mean reaches 63% only at 1.5 weeks, where control false alarms are 1.09 per user per
  month: over the 1.0 bar, and twice the 0.5 the threshold rule allows. Even 0.5 weeks
  puts control over 0.5 (0.52, worst set 0.70).
- **Cold start barely moves:** 41% to 55% at the largest rule. Fix 2 is the lever there.
- **For decision 2 this supports the proposal:** name expense clusters and cold start as
  known failures in Stage A, picked up by Stage B. There, a cushion line shown as
  information rather than a "heads up" (Stage B 7.7) does not spend the false-alarm budget.

## Not in this change

- No caller turns the rule on. If decision 2 gates expense clusters in Stage A, the rule
  and a size go to Stage A's alert rule (decision 3) with these numbers.
- Group rates on about 40 to 60 shortfalls per set are noisy: expense clusters range 32–57%
  across seeds with no cushion rule.
