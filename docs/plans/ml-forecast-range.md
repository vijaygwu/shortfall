# Plan: widen the forecast range when the outlook is uncertain (fix 1)

Date: 2026-12-08 · Status: in progress (branch `ml/forecast-range`)

The P10–P90 range should hold about 80% of outcomes. It holds 71% on ordinary synthetic
accounts and 40–65% when something changes ([hard-scenario results](ml-hard-scenarios.md)).
This fix makes the simulation honest about what it hasn't seen.

## Why the range is too narrow

1. **Paychecks are treated as certain.** Detected recurring pay always arrives, give or take
   a little in amount, so a cut or a missed paycheck is never in the range.
2. **Everything else comes from the account's own last 8 weeks.** An account with no big
   unexpected expense in those weeks gets a range that rules one out. The 8 weeks hold only
   8 distinct weekly blocks, so the range is also thin in general.

## Changes (each one a switch, measured alone and together)

| Change | What it does |
|---|---|
| A. Pooled shocks | Find large one-off expenses across all accounts' history up to the forecast date (non-recurring, at least $150 and at least 5 times the account's typical purchase). Remove them from the account's own history and add them back at the rate and sizes seen across all accounts. Every account then carries the same honest chance of a shock, rather than its own luck. |
| B. Income disruption | Measure, across all accounts up to the forecast date, how often two weeks of income falls below half its usual level, and by how much. In that share of simulated paths, scale that account's income by a factor drawn from those real drops. |
| C. Longer, recency-weighted history | Draw residual weeks from up to 16 weeks back instead of 8, weighting recent weeks more (half-life 4 weeks). |
| D. Calibration from past forecasts (only if A–C fall short) | Widen each horizon day's spread around the median by the factor that would have given 80% coverage on past forecasts whose outcomes are already known at the forecast date. |

Everything pooled uses only data up to the forecast date, so there is no look-ahead.

## How it is judged

- **On the standard Stage A data:** P10–P90 coverage moves toward 0.80, at least 60% of
  shortfalls are still caught at 1 false alarm per user per month or fewer, and error
  doesn't get worse by more than 5%.
- **On the hard data** (`ml/configs/synth_hard.yaml`, scored with `shortfall_ml.eval.scenarios`):
  coverage rises for every scenario, and the two scenarios failing the bar (`cold_start`,
  `shock_cluster`) improve. Cold start isn't expected to pass: that is fix 2.
- **Speed:** a forecast for 500 accounts stays under 2 seconds.

## Build steps

1. A–C as options on `simulate_forecast`, off at first. Tests cover each one and confirm
   no look-ahead.
2. An ablation script that runs each option alone, then all together, on both datasets.
3. Add D only if coverage is still below 0.80.
4. Turn on the winning combination by default. Then re-run the Stage A notebook numbers and
   record them, along with the new demo numbers.
5. PR (asks first).

## Results

> **Corrected in `ml-forecast-followup.md`.** These numbers pool over the scored accounts
> and count forecasts made before accounts opened. Measured honestly, with a separate
> reference population: hard coverage is 0.61 → 0.74, and cold start is 33% → 53%, which
> does **not** pass. At 0.05, hourly accounts reach the 1.0 false-alarm cap. Standard
> coverage (0.82) still meets the target.

Measured with `ml/scripts/ablate_range.py` (300 simulations, threshold chosen on the
control group). "Base" is the forecast before this fix.

### Coverage of the P10–P90 range

| Variant | Standard data | Hard data |
|---|---|---|
| Base | 0.708 | 0.658 |
| A. Pooled shocks | 0.712 | 0.661 |
| B. Income disruption | 0.734 | 0.702 |
| C. Longer history | 0.697 | 0.656 |
| A+B | 0.747 | 0.720 |
| A+B+C | 0.745 | 0.721 |
| D. Calibration alone | 0.802 | 0.749 |
| **A+B+D (now the default)** | **0.814** | **0.776** |

C made no difference and was dropped. A+B alone stopped short of 0.80, so D was added
(build step 3).

### Against the bar

- **Standard data:** coverage 0.81 (target 0.80). At the chosen threshold, 95% of
  shortfalls are caught at 0.72 false alarms per user per month, within the bar of 1.
  At a 0.5 threshold, 81% are caught at 0.11 false alarms. Error is $291, against $295
  before; the median is unchanged.
- **Hard data:** coverage rises in every group (control 0.70 → 0.82). Catch rate rises in
  every group too:
  - `cold_start`: 20% → 60%, now passing the 60% bar.
  - `shock_cluster`: 47% → 57%.
  - `job_loss`: 81% → 97%.
  - Seasonal persona: 67% → 79%.

  False alarms rise everywhere, to between 0.27 and 0.83 per user per month. All stay
  under 1.
- **Speed:** a forecast for 500 accounts takes 0.92s (it was 0.77s). The calibration takes
  2.9s, but it is fitted once per run, not per account.

### How it runs live

A and B need a population and D needs past forecasts, so a single account isn't enough:

- **Demo `refresh`:** pools over all visible customers and fits the calibration once per
  day.
- **`run.py`:** pools over a 300-account synthetic reference population ending on the
  forecast date. One forecast takes about 5s.

Every pooled statistic uses only data up to the forecast date. Tests check this for the
forecast and for the calibration.

### Still open

- `shock_cluster` (57%) is still below the bar. Fix 3, the low-cushion warning, is aimed at
  it.
- The chosen threshold sits at the bottom of the grid (0.05). That suggests shortfall
  probabilities are compressed. A calibration check (ECE, requirement M1) is the next step.
