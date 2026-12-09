# Plan: one reference population, cached

Date: 2026-12-08 · Status: done, pending review · Branch: `ml/reference-pool`

The Stage A review (on main, `db47bf4`) found three problems with the population that
pooled shocks, income drops and range calibration come from. All data is synthetic.

## Problems

| # | Problem | Effect |
|---|---|---|
| 1 | `run.py` builds its reference on seed 42, which is also the standard set's seed | The pool is the same 300 people as the standard set's first 300 accounts, so standard-set checks are scored on their own pool |
| 2 | `run.py` (seed 42, the standard config's spending range) and `ml/scripts/ablate_range.py` (seed 4242, the generator's default spending range) define the reference differently | The two disagree on 1.6% of warn decisions at 0.10, and put freelance coverage on opposite sides of 0.75 |
| 3 | Every forecast re-runs recurring detection and the pooled statistics on the 300 reference accounts | `run.py` takes 0.52 s per call after the first, about an hour for a 6,707-forecast replay |

## Changes

1. **One definition.** `shortfall_ml.forecast.reference` holds `REFERENCE_SEED = 4242`,
   300 accounts and 180 days ending on the forecast date, with the standard config's income
   types and spending range. `run.py`, the comparison script and tests all use it.
2. **Reference seed is reserved.** A test fails if any config in `ml/configs/` uses the
   reference seed. Gate seeds must not use it either.
3. **Pooled statistics computed once per date.** `pool_stats(pool_txns, as_of)` returns the
   shock rate and sizes and the income-drop share and ratios. `simulate_forecast` accepts
   it precomputed. `run.py` caches it, with the population and the range calibration, per
   forecast date.

## How it is judged

- Tests: the seed rule; `simulate_forecast` gives the same forecast whether pooled
  statistics are passed in or computed; `run.py` builds the reference population once per
  date.
- Speed: time `run.py` on the first and later calls for the same date.
- Re-run the comparison script and record any change.

## Results

- **Speed.** `run.py` takes 4.95 s on the first call for a date, then 0.01 s (it was
  0.52 s). A 6,707-forecast replay drops from about an hour to about a minute plus one
  build per date. The cache holds 8 dates, so replays run date by date.
- **Same forecasts.** Without a reference, pooling over the accounts passed in gives
  results identical to before. A test checks that passing `pool_stats` precomputed gives
  the same forecast as computing it from `pool_txns`.
- **Re-measured** (fix 1, shared reference, threshold 0.10). The numbers barely move from
  `ml-forecast-followup.md`:

  | | Before (seed 4242, generator default spending) | Now (seed 4242, standard config) |
  |---|---|---|
  | Coverage, standard data | 0.82 | 0.82 |
  | Caught / false alarms at 0.10 | 93.1% / 0.38 | 93.1% / 0.38 |
  | Coverage, hard data | 0.74 | 0.74 |
  | Hourly false alarms at 0.05 | 1.00 | 1.01 |

- **Reserved seed.** A test fails if any config in `ml/configs/` uses seed 4242. Gate
  seeds must not use it either; Stage A's gate rules should list it.
- **Not in this change.** `run.py` still crashes when the forecast date is before the
  account's first transaction, and the weekly message still warns on the 14-day chance.
  Both are in Stage A's build steps.
