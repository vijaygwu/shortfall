# 0004 — Stage A review: the gate table and the outcome

Date: 2026-12-22 (skeleton written 2026-12-10) · Status: Draft — to be filled in on 2026-12-22. Decides nothing until then.

> **Skeleton.** Every `_to fill_` is an empty slot. No number in this file is a result
> until the review fills it in from the gate run of 2026-12-21. Numbers already here are
> lines and thresholds quoted from the plans, not measurements.

Step 13 of [stage-a-concierge-forecasts.md](../plans/stage-a-concierge-forecasts.md)
(the Stage A plan): the gate table, the outcome, what follows. The tests, the outcomes and
how the run is made are fixed in that plan's section 2. The command is described in
[ml-gate.md](../plans/ml-gate.md).

All data is synthetic ([decision 0003](0003-synthetic-users-only.md)). Measured on
synthetic data (datasets `_to fill_`). It shows the model handles our generator. It says
nothing about real people.

## The run

| Item | Value |
|---|---|
| Gate seed | `_to fill_` |
| When the seed was picked (date and time; after the tag, Stage A plan section 2, item 2) | `_to fill_` |
| Seed is not one of the barred seeds 42, 4242, 1207, 11–17 | `_to fill_` |
| Tag `stage-a-v0.2`: date created, commit | `_to fill_` |
| Commit as `gate.md` / `gate.json` print it; `git status --porcelain` clean before the run | `_to fill_` |
| Command line as run | `_to fill_` |
| Where it ran (the laptop, `ml/.venv` from `requirements/dev.lock`) | `_to fill_` |
| `--jobs` | `_to fill_` |
| Alert threshold and paths, as `gate.md` prints them (line: `DEFAULT_THRESHOLD = 0.10`, 1,000 paths) | `_to fill_` |
| Dataset id: gate set | `_to fill_` |
| Dataset id: reference population | `_to fill_` |
| Dataset id: standard set (T4b) | `_to fill_` |
| Exit code; "Errors" section of `gate.md` empty? | `_to fill_` |
| Run time, total and per phase: report, standard set, replay (seconds) | `_to fill_` |
| Peak memory: whole process tree (sampled every 5 seconds), main process, largest replay worker (`replay_peak_rss_gb`) (GB) | `_to fill_` |
| Output folder (outside the repo) and its size | `_to fill_` |

## The gate table

Copied from `gate.md`. A gated rate needs at least 400 shortfalls (ML-S18); a group under
400 does not pass. Intervals are 95%, resampled by account. Tipped and seasonal are held
out: they never fit or accepted anything, and on the gate run their rows are printed and
gated in T1 and T2 like every other row (ml-gate.md, "How 7.5 reads here"). `cold_start`
and `shock_cluster` are reported and not gated (Stage A decision 2).

### Result per test

| Test | Line | Result |
|---|---|---|
| T1 | Each of the 15 gated groups: at least 400 shortfalls, at least 60% caught 7 days ahead, at most 1.0 false alarm per user per month | `_to fill_` (`_to fill_` of 15 groups) |
| T2 | Each of the 15 gated groups: (a) ETS at the simulation's false-alarm rate catches fewer; (b) the simulation's 14-day mean error is below ETS's and repeat last week's | `_to fill_` (`_to fill_` of 15 groups) |
| T3 | Control P10–P90 coverage between 0.75 and 0.85 | `_to fill_` |
| T4 | (a) Freelance control coverage between 0.75 and 0.85; (b) freelance mean error on the standard set, seed 42, at most $814 | `_to fill_` (T4a `_to fill_`, T4b `_to fill_`) |
| T5 | Every T5a–T5e check row of the replay passes | `_to fill_` |
| The set can fail | Repeat last week catches under 60% on all forecasts | `_to fill_` |

### T1: caught 7 days ahead and false alarms

| Group | Gated | Accounts | Forecasts | Shortfalls | Caught | Share caught (95%) | False alarms / user / month (95%) | Result |
|---|---|---|---|---|---|---|---|---|
| All forecasts | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Control | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Gig | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Hourly | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Freelance | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Two jobs | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Salaried | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Tipped (held out) | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Seasonal (held out) | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `income_drop` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `job_loss` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `pay_delay` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `rent_increase` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `new_bill` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `bnpl` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `cold_start` | no | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | reported |
| `shock_cluster` | no | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | reported |

Lowest gated group and its share caught: `_to fill_`.

### T2: the simulation against both baselines

| Group | Gated | Shortfalls | (a) Simulation caught | (a) ETS caught at the same false-alarm rate | (b) Simulation mean error, 14 days | (b) ETS mean error | (b) Repeat last week mean error | Result |
|---|---|---|---|---|---|---|---|---|
| All forecasts | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Control | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Gig | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Hourly | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Freelance | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Two jobs | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Salaried | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Tipped (held out) | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Seasonal (held out) | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `income_drop` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `job_loss` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `pay_delay` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `rent_increase` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `new_bill` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `bnpl` | yes | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| `cold_start` | no | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | reported |
| `shock_cluster` | no | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | reported |

### T3 and T4: the range and freelance income

| Test | Group | Line | Accounts | Forecasts | Value (95%) | Result |
|---|---|---|---|---|---|---|
| T3 | Control | P10–P90 coverage between 0.75 and 0.85 | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| T4a | Freelance control | P10–P90 coverage between 0.75 and 0.85 | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| T4b | Freelance, standard set (seed 42) | Mean error over 14 days at most $814 (the tag's) | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |

The seed-42 row (pinned in CI, FR-A9), as `gate.md` prints it: `_to fill_`.

### T5: the replay of the 490-participant panel

| Test | Check (as `eval/pilot.py` names it) | Passed of total | Result |
|---|---|---|---|
| T5a | Full history in all 7 layouts round-trips to the cent | `_to fill_` | `_to fill_` |
| T5b | Stored balance on the forecast date equals the generator's after each import | `_to fill_` | `_to fill_` |
| T5c | Every participant-week returns a forecast and a message | `_to fill_` | `_to fill_` |
| T5d | Saved record equals the batch row: warn, 7/14-day chance, P10/P50/P90 within 1 cent | `_to fill_` | `_to fill_` |
| T5d | Saved message equals the message from the generator's own rows (layout makes no difference) | `_to fill_` | `_to fill_` |
| T5d | The 7 full-history imports give one message on the last forecast date | `_to fill_` | `_to fill_` |
| T5e | Every figure in a saved message (and the printout above it) matches its record | `_to fill_` | `_to fill_` |
| T5e | 'Heads up' appears exactly when the rule fires | `_to fill_` | `_to fill_` |
| T5e | No 'on track' under 60 days of history | `_to fill_` | `_to fill_` |
| T5e | Every saved file names its dataset | `_to fill_` | `_to fill_` |

Participant-weeks in the panel: `_to fill_`. Figures checked: `_to fill_`.

### The set can fail

| Check | Line | Caught | Share caught | False alarms / user / month | Result |
|---|---|---|---|---|---|
| Repeat last week, all forecasts | Under 60% caught (section 2, item 9; ML-S16) | `_to fill_` of `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |

### Known failures, reported and not gated (decision 2)

| Known failure | Number on the gate set | Picked up by |
|---|---|---|
| `cold_start` | `_to fill_` (from the T1 table) | Stage B row 3; requirements C1, C2 |
| `shock_cluster` | `_to fill_` (from the T1 table) | Stage B row 2 |
| The stated 7-day chance reads high (decision 3: the message keeps the percentage, and this record says it reads high) | `_to fill_` (the "Known failure" row of `gate.md`: bins off by more than 10 points, the worst bin) | Stage B row 4 |

Reliability table, 10 equal bins, from `report.md` (Stage A plan section 2 says the review
record prints it):

| Bin | Forecasts | Stated chance | Happened | Gap (points) |
|---|---|---|---|---|
| `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |

### Rehearsals, for comparison only

A rehearsal decides nothing. These rows are here to show the gate run behaved like them.

| Run | Seed | Commit | Outcome line | T1 (of 15) | T2 (of 15) | T3 | T4a | T4b | T5 | Set can fail | Lowest T1 group | Run time | Peak memory (tree) | `--jobs` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rehearsal 1, 2026-12-16 ([ml-rehearsal-1.md](../plans/ml-rehearsal-1.md), 7.1) | 11 | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Rehearsal 2, 2026-12-18 (its run sheet: `_to fill_`) | 12 | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |
| Gate run, 2026-12-21 | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` | `_to fill_` |

Step 9b, in or out (decision 14; checkpoint 3, 2026-12-18): `_to fill_`.

## The other two things CONTINUE needs

| Item | Line (Stage A plan, section 2) | State on 2026-12-22 |
|---|---|---|
| Step 12: the stale-wording sweep (CO-A3) | No file in the repo still describes real participants | `_to fill_` (merged 2026-12-10 as PR #23, per the plan; re-checked on the review day: `_to fill_`) |
| The model-risk row for Stage A (section 8) | The model index in cross-ml-platform.md is the inventory; every result carries its limitation line; the gate numbers come from this protocol | `_to fill_` |

## Security review

Every Stage A row of cross-fraud-and-risk.md checked against the code and the settings on
2026-12-21 (its step 5; Stage A plan section 9):

| Row | Result | Note |
|---|---|---|
| `_to fill_` | `_to fill_` | `_to fill_` |

## Outcome

**Outcome:** `_to fill_` (KILL / ONE RETRY / HOLD / CONTINUE)

**The rule that produced it:** `_to fill_` (quote the outcome line of `gate.md` and the
row of the Stage A plan's section 2 table it matches).

The rules, as decided:

- The outcome is computed by the gate command from the table and recorded here by the
  review (ml-gate.md, "The outcome").
- **KILL:** T1 fails on all forecasts or on the control group.
- **ONE RETRY:** T1 fails in another group; or T2, T3 or T4 fails; or the set is too easy
  (repeat last week catches 60% or more, section 2, item 9).
- **HOLD:** only T5 fails, or no gate run happened by 2026-12-21. **A crash gives HOLD:**
  if the report, the standard set or the replay stopped with an error, T1–T4 did not all
  run, there is no complete gate run, and the result is HOLD, not KILL (ml-gate.md, "The
  outcome"; Stage B section 2, "no complete gate run").
- **Tipped and seasonal are gated in T1 and T2,** like the other 13 groups, although they
  are held out from tuning (ml-gate.md, "How 7.5 reads here").
- **CONTINUE:** T1–T5 all pass, **and** step 12 is merged, **and** the model-risk row for
  Stage A is met. The command cannot see the last two; this record checks them above.

### What follows from each outcome

The reviewer keeps the one that applies and deletes the other three.

**If CONTINUE.**
- Stage A plan: CONTINUE, once step 12 and the model-risk row are in; if one is missing,
  the day it lands. Stage B's gate in is met (its section 2, line 1). Its day 0 is the day
  CONTINUE is declared. Step 13 records the gate table (this file).
- Stage B plan: day 0 is 2026-12-22; "day N" is N days later. Decisions 4, 6 and 17 are
  asked that day, so steps 2, 3 and 5 can start. Stage B's own review is on day 84,
  2027-03-16. Stage B step 1 copies this record's figures into its 7.1.
- Day 0 as declared: `_to fill_`.

**If ONE RETRY.**
- Stage A plan: fixes until 2026-12-31. Tag `stage-a-v0.3` on 2027-01-02. One gate run on
  2027-01-04, on a new seed picked that day. Review on 2027-01-05 (decision 1). If T1
  fails again: KILL. If only T2, T3 or T4 fails again, it comes to the founder with the
  numbers: carry it into Stage B as a named known failure (its rows 5 and 6 test the range
  and the income types again), or KILL.
- Stage B plan: Stage B waits. CONTINUE at the second review makes day 0 2027-01-05 and
  moves every Stage B date by 14 days (its review to 2027-03-30). A carried miss is written
  by Stage B step 1 beside the row that tests it again: T2(a) beside the classifier's
  baseline (its 7.4; rows 1–2); T2(b) and T4b beside the forecaster's baseline (its 7.5);
  T3 and T4a beside row 5. A HOLD at the second review follows the HOLD consequence below.
- Failing tests and groups: `_to fill_`.

**If HOLD.**
- Stage A plan: a defect in the path, not a verdict on the forecast. Stage B stays closed.
  The defect is fixed and T5 runs again on the same seed. If the fix touches forecast code,
  the whole gate runs again on a new seed. Still open on 2027-01-05: it comes to the
  founder, for more time or KILL.
- Stage B plan: Stage B stays closed. Day 0 is the day CONTINUE is declared.
- The defect (from `t5.md` or "Errors"): `_to fill_`.

**If KILL.**
- Stage A plan: the memo's rule: change direction. Stage B does not start. This record says
  which number failed and on which dataset: `_to fill_`. Next comes a new memo that
  re-tests the wedge (credit building or scam protection) or the segment, on synthetic
  data. The generator, importer and gate harness are kept.
- Stage B plan: Stage B does not start. Its plan is closed by this review record; a new
  memo comes next.

## What follows

To-dos for the pull request of 2026-12-22 that fills in this record. **None is done in this
skeleton's pull request.**

- [ ] Fill in every `_to fill_` above from `gate.md`, `gate.json`, `report.md` and `t5.md`
      of the gate run. Keep only tables of totals and the dataset ids; no CSV and no saved
      forecast is committed (Stage A plan, section 6).
- [ ] Keep one outcome under "What follows from each outcome" and delete the other three.
- [ ] Change the status line to the decision, e.g. "Status: accepted".
- [ ] Remove `docs/plans/stage-a-forecast.md` (step 13; decision 10).
- [ ] Update the Stage A index row in `docs/plans/README.md`, and the paragraph there that
      says `stage-a-forecast.md` stays until this record removes it (step 13; decision 10).
- [ ] `docs/decisions/` has no index file today. If one exists by 2026-12-22, add this
      record's row to it in the same pull request.
- [ ] After that pull request merges: delete the pilot files under `data/pilot/` and the
      gate output folder (Stage A plan, section 6, "Retention and deletion").

## Known limits

- **Synthetic data only** (decision 0003). Every number describes the generator, not
  people. A pass shows the forecast handles `synth.py`, nothing more. Demand is out of
  scope and is not a gate.
- **The two hardest groups sit outside the gate:** `cold_start` and `shock_cluster`.
  Stage A can pass while failing both (decision 2).
- **The stated chance reads high** and the message quotes it (decision 3). Not fixed in
  Stage A; Stage B row 4.
- **T4a sits at the noise edge.** On development seeds it passed the 0.75 line by less than
  its own interval; step 9b was the margin fix (decision 14). The margin on the gate seed:
  `_to fill_`.
- **T5d asks for equality,** because two random seeds alone disagree on 0.9–1.3% of warn
  decisions; a line under 100% would pass or fail on noise.
- **ETS differs between the laptop and Docker** in the last digit (Apple's Accelerate
  against OpenBLAS; a lock file cannot pin it). T2 compares the simulation with ETS, so the
  gate numbers are stated from the laptop, in `ml/.venv` from `requirements/dev.lock`. The
  ETS column is not part of the FR-A9 pin. Every simulation digit is the same in both.
- **Seasonal is the closest gated group** on development seeds and is held out, so no step
  was tuned on it. Its gate-seed number: `_to fill_`.
- **Tuning to the test:** the 8 development seeds were reused for every fix. The gate seed
  is fresh and used once.
- **Scenario rows overlap.** The one-scenario runs of ML-A4 wait until after the review.
- **The importer is only tested on our own writer's files.** CO-A4 forbids real exports.
- **The baseline is flattered too:** the simulation works much as the generator does
  (cross-ml-platform.md, "What the numbers cannot say").
- **The second half of "not too easy"**, an oracle that must pass, is built in Stage B
  (its step 4).
- Anything else found on the review day: `_to fill_`.
