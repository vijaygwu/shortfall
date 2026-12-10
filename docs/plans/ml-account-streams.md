# Plan: the same forecast alone or in a batch (Stage A step 5)

Date: 2026-12-09 · Status: done, pending review · Branch: `ml/account-streams`

Stage A's step 5 (stage-a-concierge-forecasts.md, section 9, and finding 11). All data synthetic.

## Changes

1. **Each account has its own random streams.** `forecast/simulate.py` adds
   `account_rngs(seed, as_of, accounts)`: four generators per account, from a seed
   sequence keyed by the seed, the forecast date and a hash of the account id. Each kind
   of draw has its own stream: bill and pay amounts, past weeks, income drops, shocks.
   Every draw `simulate_forecast` makes for an account comes from those streams. So the
   forecast does not depend on which other accounts are in the call, or in what order.
2. **Past weeks are drawn evenly from the account's own open days.** `_block_draws` picks
   each block's start among the weekday-matched days on or after the account's first
   open day. Before, every account shared one draw, and days before opening were moved
   forward by whole weeks, so a late opener's first open week filled most of its
   simulated days (finding 11: 90% in a batch). An account open less than a block wraps
   within its open days, as before.
3. **Bill and pay amounts are drawn in date order within an account.** The merchant name
   breaks ties only. A rename like step 1b's no longer reorders the draws, unless two
   flows share a date, kind and amount.

The candidate start days are defined by date, not by position in the window. The batch
window starts at the earliest transaction of any account, the alone window at the
account's own first one, and both give the same days.

## Tests

`ml/tests/test_account_streams.py`, 5 tests:

- **60 synthetic accounts, 10 of them late openers**, at a date when every late opener
  is open but none for the whole lookback. The test compares one batch, three chunks
  (17, 24 and 19 accounts), and 19 accounts one at a time: 9 steady accounts and all 10
  late openers. It runs with and without a range calibration, with the same pool, paths
  and seed. P10, P50, P90 and both chances are equal exactly.
- **Order of accounts does not matter.**
- **Streams differ by seed, date and account.**
- **A late opener draws each open week about equally often** (between 20% and 30% each,
  over 4 open weeks).

On `main`'s code, the same 60 accounts give a different P50 alone than in the batch for
all 60, and the 7-day chance moves by more than 0.1 for one. On this branch: 0 of 60.
201 tests pass.

## Table A before and after (synthetic data)

`ml/scripts/acceptance_table.py --jobs 8` on `main` (`b7385b1`) and on this branch. Same
accounts, forecasts and shortfalls in every row. Runs take 102 seconds both ways.

| Group | Caught, before → after | Share caught | False alarms / user / month | P10–P90 coverage | Mean error | ETS caught at the same rate |
|---|---|---|---|---|---|---|
| All five types | 3,013 → 2,998 of 3,489 | 86.4% → 85.9% | 0.41 → 0.41 | 0.730 → 0.732 | $398 → $393 | 50.2% → 50.0% |
| Control | 516 → 515 of 544 | 94.9% → 94.7% | 0.40 → 0.40 | 0.817 → 0.817 | $315 → $315 | 50.9% → 50.9% |
| Gig | 924 → 918 of 1,065 | 86.8% → 86.2% | 0.45 → 0.45 | 0.740 → 0.743 | $289 → $287 | 56.1% → 56.1% |
| Hourly | 1,268 → 1,263 of 1,460 | 86.8% → 86.5% | 0.56 → 0.56 | 0.722 → 0.725 | $340 → $335 | 48.2% → 47.9% |
| Freelance | 342 → 342 of 377 | 90.7% → 90.7% | 0.33 → 0.32 | 0.713 → 0.715 | $826 → $816 | 63.9% → 62.3% |
| Two jobs | 285 → 282 of 342 | 83.3% → 82.5% | 0.49 → 0.49 | 0.755 → 0.756 | $282 → $279 | 38.0% → 37.7% |
| Salaried | 194 → 193 of 245 | 79.2% → 78.8% | 0.15 → 0.15 | 0.725 → 0.729 | $422 → $414 | 38.0% → 38.8% |
| `income_drop` | 248 → 246 of 284 | 87.3% → 86.6% | 0.44 → 0.44 | 0.662 → 0.661 | $464 → $459 | 51.8% → 51.8% |
| `job_loss` | 281 → 277 of 352 | 79.8% → 78.7% | 0.37 → 0.37 | 0.397 → 0.397 | $681 → $677 | 58.8% → 58.8% |
| `pay_delay` | 295 → 287 of 349 | 84.5% → 82.2% | 0.42 → 0.43 | 0.674 → 0.676 | $409 → $402 | 55.0% → 55.3% |
| `rent_increase` | 392 → 391 of 460 | 85.2% → 85.0% | 0.36 → 0.35 | 0.700 → 0.706 | $424 → $416 | 50.0% → 49.8% |
| `new_bill` | 405 → 402 of 486 | 83.3% → 82.7% | 0.44 → 0.43 | 0.683 → 0.686 | $431 → $423 | 55.8% → 55.6% |
| `bnpl` | 242 → 244 of 283 | 85.5% → 86.2% | 0.38 → 0.38 | 0.708 → 0.711 | $417 → $407 | 54.4% → 54.1% |

Control coverage by income type, before → after: gig 0.838 → 0.837, hourly 0.811 →
0.812, freelance 0.764 → 0.766 (interval 0.749–0.782), two jobs 0.835 → 0.834, salaried
0.827 → 0.826.

**Accepted on Table A** (7.5):

- T1: 13 of 13. The lowest is `job_loss`, 78.7%, and the most false alarms are hourly's 0.56.
- T2 fails only after a job loss, as before: mean error $677 against ETS's $631.
- T3: control coverage 0.817, in the 0.75–0.85 band.
- T4a: freelance control coverage 0.766, in the band.

Every change is inside its row's interval. Mean error falls in 12 of 13 rows, and
coverage rises in 10. The share caught falls by 0.5 points overall (15 of 3,489); the
largest drop is `pay_delay`, 2.3 points (8 of 349). Table B is not printed: 7.5 allows
that only after the founder records the acceptance.
