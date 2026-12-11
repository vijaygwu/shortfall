# Plan: freelance coverage (Stage A step 9b)

Date: 2026-12-10 · Status: draft, held under the code freeze · Branch: `ml/freelance-coverage`, based on `main` at a29261a

On Table A, freelance control coverage (T4a) goes from 0.773 (0.756–0.789) to 0.792
(0.775–0.808). T1 and T2 stay at 13 of 13, T3 goes from 0.821 to 0.834 and T4b from $801
to $802. The change makes the reference population larger and gives the range calibration
more past dates. It widens the range for every income type, freelance a little more than
the rest. All data is synthetic.

This is step 9b of `stage-a-concierge-forecasts.md` (row 9b; finding 13 in 7.4; decision 14).
Decision 14 says step 9b is built only if rehearsal 1 (2026-12-16) reads freelance control
coverage under 0.77. This branch is drafted ahead of that, and **it merges only if
rehearsal 1 reads under 0.77 and the founder says yes**. Nothing under `ml/src` or
`ml/configs` merges during the freeze without that yes.

## 1. Goal
Raise freelance control coverage on Table A clearly above 0.77. T3 must stay in 0.75–0.85,
T1 and T2 at 13 of 13, and T4b at $814 or less. **Met: 0.792, with the interval's lower
end at 0.775.**

## 2. Gate in / gate out
- **Gate in:** step 9a (one pool, `ml-one-pool.md`), step 8 (`ml-lost-pay.md`), Table A on
  `main` at a29261a: T1 13/13, T2 13/13, T3 0.821, T4a 0.773, T4b $801.
- **Merge or close:** if rehearsal 1 (2026-12-16) reads T4a under 0.77, this goes to the
  founder for a yes. If it reads 0.77 or more, step 9b is cut (decision 14) and this
  pull request is closed unmerged.

## 3. Scope
- **In:** `ml/configs/synth_reference.yaml` (`n_accounts` 300 → 1,200);
  `forecast/reference.py` (`CALIBRATION_PAST = 8` past forecast dates, was
  `fit_range_scale`'s default of 4; the written-out fallback config, 1,200 accounts);
  tests; this plan.
- **Out:** a separate calibration for freelance or any income type. That was tried in
  finding 13 and failed, and one calibration for everyone is a property step 9a wanted.
  No change to the simulation itself, the alert rule or the target of 0.80.

## 4. Product
Nothing new for the customer. The P10 (bad case) quoted in the weekly message sits a
little further from the likely case for every account. The 7-day chance moves with it, so
there are slightly more warnings (false alarms 0.39 → 0.42 per control user per month,
still under the 1.0 cap).

## 5. Architecture
There are no new modules. The reference population is still built once per process and its
pool and calibration are still cached per date (`forecast/reference.py`). The 1,200-account
population is a superset of the 300 before: `generate` draws income types and account
seeds in order, so accounts 1–300 are the old population's 300 exactly
(`test_larger_reference_keeps_the_first_300_accounts`). Its dataset id changes, and every
saved record names the new one.

## 6. Data
Synthetic only (decision 0003). The reference seed is still 4242, and it is still reserved.
No real data, no new labels.

## 7. AI/ML

**Change.** The range calibration (`range_scale`) picks one stretch factor per horizon day.
That factor gives 80% P10–P90 coverage on the reference population's own past forecasts.
Before, those were 300 accounts × 4 past dates. Now they are 1,200 accounts × 8 past dates,
a week apart. Pooled shocks and income drops also come from the 1,200.

**Why it lifts freelance more than the others.** Freelance income arrives in large,
irregular lumps, so its misses are the far tail of the pool's outcomes. A calibration
that sees more dates sees more of the weeks when a lump came late. That stretches the
range on the days freelance misses most. The other types gain too, but less: +0.007 to
+0.012 against freelance's +0.019.

### Every try (Table A, development seeds only)

The first three rows come from finding 13 and were measured when T4a on `main` read 0.764.
The rest were measured on this branch against today's 0.773. No tuning used seeds 42,
4242, 1207 or 11–17 beyond what `acceptance_table.py` runs by default. The seed-42 set was
scored once, on the chosen setting only, to check T4b.

| # | Try | T1 | T2 | T3 control coverage | T4a freelance control coverage (95%) | Result |
|---|---|---|---|---|---|---|
| — | `main` (300 accounts, 4 past dates) | 13/13 | 13/13 | 0.821 | 0.773 (0.756–0.789) | baseline |
| A | A separate calibration for accounts with no detected pay stream (finding 13) | | | | 0.760 | failed |
| B | Look-back 112 days, 28-day half-life (finding 13) | | | | 0.756 | failed |
| C | Look-back 84 days (finding 13) | | | | 0.760 | failed |
| 1 | Reference 600 accounts | 13/13 | 13/13 | 0.821 | 0.777 (0.760–0.793) | +0.004: noise |
| 2 | Reference 1,200 accounts | 13/13 | 13/13 | 0.824 | 0.780 (0.763–0.797) | +0.007: noise |
| 3 | Reference 2,400 accounts | 13/13 | 13/13 | 0.823 | 0.780 (0.763–0.796) | +0.007: flat after 1,200 |
| 4 | 300 accounts, 8 past dates | 13/13 | 13/13 | 0.833 | 0.786 (0.769–0.803) | +0.013: under the half-width |
| **5** | **1,200 accounts, 8 past dates (this branch)** | **13/13** | **13/13** | **0.834** | **0.792 (0.775–0.808)** | **+0.019: chosen** |

The larger pool alone, the untried idea from finding 13, gives at most +0.007 and stops
growing after 1,200 accounts. Most of the gain comes from more past dates. The two effects
roughly add up.

### Table A before and after (synthetic data)

`ml/scripts/acceptance_table.py --jobs 8`. Before is `main` at a29261a, after is this
branch. The accounts, forecasts and shortfalls are the same in every row.

| Group | Caught, before → after | Share caught | False alarms / user / month | P10–P90 coverage (95%), before → after | Mean error | ETS: mean error |
|---|---|---|---|---|---|---|
| All five types | 3,003 → 3,013 of 3,489 | 86.1% → 86.4% | 0.41 → 0.43 | 0.744 (0.740–0.748) → 0.756 (0.752–0.760) | $382 → $382 | $648 |
| Control | 514 → 515 of 544 | 94.5% → 94.7% | 0.39 → 0.42 | 0.821 (0.815–0.828) → 0.834 (0.827–0.840) | $315 → $315 | $614 |
| Gig | 920 → 929 of 1,065 | 86.4% → 87.2% | 0.45 → 0.48 | 0.758 (0.752–0.765) → 0.772 (0.765–0.778) | $276 → $276 | $467 |
| Hourly | 1,262 → 1,263 of 1,460 | 86.4% → 86.5% | 0.55 → 0.58 | 0.736 (0.729–0.744) → 0.747 (0.740–0.755) | $324 → $324 | $589 |
| Freelance | 343 → 343 of 377 | 91.0% → 91.0% | 0.32 → 0.34 | 0.722 (0.711–0.732) → 0.738 (0.728–0.749) | $811 → $812 | $983 |
| Two jobs | 284 → 284 of 342 | 83.0% → 83.0% | 0.47 → 0.52 | 0.764 (0.752–0.776) → 0.775 (0.763–0.787) | $274 → $274 | $510 |
| Salaried | 194 → 194 of 245 | 79.2% → 79.2% | 0.15 → 0.15 | 0.739 (0.730–0.749) → 0.747 (0.737–0.757) | $396 → $396 | $911 |
| `income_drop` | 246 → 247 of 284 | 86.6% → 87.0% | 0.43 → 0.46 | 0.671 (0.654–0.688) → 0.685 (0.668–0.703) | $446 → $447 | $567 |
| `job_loss` | 280 → 283 of 352 | 79.5% → 80.4% | 0.39 → 0.42 | 0.520 (0.502–0.537) → 0.530 (0.512–0.548) | $520 → $520 | $631 |
| `pay_delay` | 288 → 289 of 349 | 82.5% → 82.8% | 0.42 → 0.43 | 0.680 (0.667–0.692) → 0.691 (0.678–0.703) | $403 → $403 | $626 |
| `rent_increase` | 394 → 395 of 460 | 85.7% → 85.9% | 0.36 → 0.37 | 0.718 (0.706–0.728) → 0.731 (0.720–0.742) | $403 → $403 | $666 |
| `new_bill` | 406 → 408 of 486 | 83.5% → 84.0% | 0.43 → 0.45 | 0.700 (0.689–0.712) → 0.713 (0.701–0.724) | $407 → $407 | $669 |
| `bnpl` | 244 → 243 of 283 | 86.2% → 85.9% | 0.39 → 0.40 | 0.725 (0.711–0.739) → 0.739 (0.725–0.753) | $399 → $399 | $650 |

Control coverage by income type:

| Income type | Control accounts | Coverage before (95%) | Coverage after (95%) | Change |
|---|---|---|---|---|
| Gig | 171 | 0.841 (0.832–0.849) | 0.853 (0.845–0.861) | +0.012 |
| Hourly | 145 | 0.817 (0.803–0.830) | 0.829 (0.815–0.842) | +0.012 |
| Freelance | 79 | 0.773 (0.756–0.789) | 0.792 (0.775–0.808) | +0.019 |
| Two jobs | 38 | 0.834 (0.810–0.856) | 0.844 (0.820–0.867) | +0.010 |
| Salaried | 73 | 0.831 (0.814–0.846) | 0.838 (0.821–0.853) | +0.007 |
| All control | 506 | 0.821 (0.815–0.828) | 0.834 (0.827–0.840) | +0.013 |

**Against the done-when line:** T1 13 of 13 (lowest salaried, 79.2%; most false alarms
hourly's 0.58). T2 13 of 13: ETS catches fewer in every row at the simulation's rate, and
the simulation's mean error is below both baselines in every row. T3 0.834, in its band.
T4a 0.792. T4b $802 on the standard set (seed 42), against the $814 line. Table B is not
printed (7.5).

**How big the gain is.** +0.019 is about 1.1 times the T4a interval's half-width
(±0.017 on 79 accounts). Before and after score the same accounts on the same draws, so
the difference itself is not resampling noise. But two-thirds of it (+0.013) is the whole
control group's range getting wider. The freelance-specific part is about +0.006, which
is noise-sized. The honest reading: the range got wider for everyone, which carries
freelance over the line with a small margin. It is not a freelance fix. Whether 0.77 holds
on the gate seed is for rehearsal 1 to say.

**Side effects.** Gig control coverage goes to 0.853, just over 0.85. That is not a gated
line (T3 is the whole control group), but it is the first sign of the range running wide.
False alarms rise by 0.01–0.05 per user per month in every row, all far under 1.0. Mean
error is unchanged: the median is not moved by the calibration.

### Seed-42 rows (FR-A9, pinned in `tests/test_gate.py`)

| Standard set, seed 42 | Before | After |
|---|---|---|
| All forecasts: false alarms / user / month | 0.36 (0.32–0.41) | 0.38 (0.33–0.43) |
| All forecasts: P10–P90 coverage | 0.824 (0.817–0.830) | 0.836 (0.830–0.843) |
| Freelance: P10–P90 coverage | 0.772 (0.753–0.791) | 0.793 (0.774–0.813) |
| Freelance: mean error (T4b) | $801 | $802 |

The pinned lines in `tests/test_gate.py` move on purpose in this pull request, as that
file asks.

### Tests
- `test_larger_reference_keeps_the_first_300_accounts`: the 1,200-account population's
  first 300 accounts equal the 300-account population's, and the calibration uses 8 past
  dates.
- `test_cached_pools_give_the_same_calibration` passes `CALIBRATION_PAST`.
- The written-out fallback config (1,200 accounts) still equals the YAML.
- `test_the_seed_42_row_is_pinned`: the new seed-42 rows. `test_tiny_rehearsal_lists_every_test_and_group`:
  the new reference id, `gen1.3.0-bd64110d-s4242` (was `gen1.3.0-6a536f62-s4242`).
- In the repo's `test` container, the full suite ran with 278 passed and 1 failed: the
  tiny rehearsal still pinned the old reference id. After that pin was updated,
  `tests/test_gate.py` was run again in the container: 17 passed.

## 8. Compliance and legal
Nothing changes. All data is synthetic (`cross-compliance.md`).

## 9. Security and fraud
Nothing changes.

## 10. Build steps
| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | This branch: the config, constant and tests above; Table A before and after | agent | S | 9a |
| 2 | Rehearsal 1 reads T4a (2026-12-16) | me | — | — |
| 3 | If it reads under 0.77: re-run a rehearsal on this branch, check the gate's run time, founder's yes, merge | you | S | 2 |

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Pool and calibration for one new forecast date, one core | | | 3.6 s → 27.2 s (measured, laptop) |
| Table A, `--jobs 8` | | | about 80–90 s → 138 s (measured, laptop) |
| `ml/tests/test_reference.py` | | | 87 s locally (measured) |
| Full test suite in the `test` container | | | 11 min 39 s on this branch (measured; `main` not re-timed). The tiny gate rehearsal fixture alone takes 377 s: report 142 s, standard set 233 s |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| The gain is mostly general widening, not a freelance fix; at gate size the margin may be small | T4a could still read near 0.77 on the gate seed | A rehearsal on this branch | before any merge |
| Each new date costs about 7.5 times as much (27 s against 3.6 s) | `run.py`'s first forecast of a date goes from about 6 s to about 30 s. The gate and pilot replay preload dates in parallel; their 30-minute bound was not re-measured here | Time one rehearsal on this branch (`eval/gate.py --rehearsal`) | before any merge |
| Gig control coverage 0.853, over 0.85 | Not gated today; a sign the range is running wide | Watch it in rehearsal 1 | 2026-12-16 |

## 13. Decisions needed from you
- [ ] Merge step 9b only if rehearsal 1 reads T4a under 0.77. Proposed: yes, after a
  rehearsal on this branch shows T4a at 0.77 or more, T3 in its band and the gate under
  30 minutes. Otherwise close it unmerged, as decision 14 says.
