# Plan: the gate config and one command (Stage A step 11)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/gate`, based on `ml/pilot`

Stage A's step 11 (stage-a-concierge-forecasts.md, section 10; the tests and the outcomes
in section 2; the hold-out rule in 7.5; FR-A9 in cross-fraud-and-risk.md and
cross-ml-platform.md). All data synthetic.

## Changes

1. **`ml/configs/synth_gate.yaml`, new.** The gate set: the hard config's income mix,
   spending and scenarios at 12,000 accounts (decision 5). The dates are the reference
   population's, 2026-06-01 for 180 days, which give 16 forecast Thursdays, 2026-07-30 to
   2026-11-12. The seed is `null`, because the founder picks it on 2026-12-21. The command
   needs `--seed`, and `gate_config` refuses a config that carries a seed of its own.
   Every other field equals `synth_hard.yaml`. So a gate set and the hard config at
   `--n-accounts 12000` with the same seed have one dataset id. Seed 11's gate set is the
   gate-size batch in the plan's 7.3.
2. **`ml/src/shortfall_ml/eval/gate.py`, new.**
   `python -m shortfall_ml.eval.gate --seed N [--rehearsal] [--jobs N] [--out DIR] [--n-accounts N] [--panel N] [--dates N]`.
   - **The report (T1–T4).** `eval.scenarios.score_seeds` scores the gate set with all
     three methods, at 1,000 paths and at `DEFAULT_THRESHOLD`, against the one reference
     population. Then `gate_table` runs over all accounts for the 15 gated groups and the
     2 that are not gated. `control_by_type` gives T3 and T4a. The full gate report goes to
     `report.md`, with Table A and Table B.
   - **T4b.** The command also scores the standard set (`synth.yaml`, seed 42, 500
     accounts) and checks freelance mean error against the tag's $814 (decision 7). It
     prints the set's all-forecasts and freelance rows as "the seed-42 row".
   - **The replay (T5).** `eval.pilot.run_pilot` replays the 490-participant panel of the
     same gate set into `pilot/<dataset id>/`. Each T5 check row goes into the table.
   - **One table**, in `gate.md` (and in `gate.json`). It has a result line per test and
     the outcome. Then it has one row per test and group: the line, the numbers with
     their counts, the 95% intervals that the report has, and PASS, FAIL or "reported".
     The header names the three dataset ids: the gate set, the reference population and
     the standard set. It also names the threshold, the paths, the commit and `--jobs`.
   - **Refusals.** Seeds 42, 4242, 1207 and 11–17 are refused without `--rehearsal`. So
     are `--n-accounts`, `--panel` and `--dates`, which are only for tests. So is an
     `--out` folder inside the repo or one that is not empty: the set is scored once, and
     nothing is overwritten. Every refusal happens before any work starts.
   - **`--rehearsal`** marks every output. It writes a `REHEARSAL` file, a first line in
     `gate.md`, `report.md`, the replay's `t5.md` and the reading pack, and
     `"rehearsal": true` in `gate.json` and `t5.json`. The outcome reads "if this were the
     gate run (a rehearsal decides nothing)".
   - **A test that was not run counts as failed.** If the report, the standard set or
     the replay stops with an error, the table still gets written. The tests involved are
     marked FAIL with "not run: ...", the traceback goes under "Errors", and the command
     exits 1.

## The groups and the held-out rows

The 15 gated groups for T1 and T2 come from section 2: all forecasts, control, the 7
income types (gig, hourly, freelance, two jobs, salaried, tipped, seasonal) and the 6
scenarios. `cold_start` and `shock_cluster` are printed with the same numbers and marked
"reported". They never pass or fail, and they never change the outcome. The third known
failure, the stated chance, gets one "reported" row: the bins off by more than 10 points
and the worst bin. The reliability table itself is in `report.md`.

**How 7.5 reads here.** Tipped and seasonal never fit or accept anything. That is why
development runs print Table B only after a step is accepted. But section 2 lists both
among the 15 gated groups, and 7.5 says "rehearsals and the gate run print every group".
So on this command the held-out rows are printed, and they are gated like any other row.
On a rehearsal they decide nothing. A held-out row in a rehearsal can only prompt a
general fix, which is accepted on Table A. "All forecasts" covers every account, the
held-out types included, as Table B's row does. The scenario rows also run over all
accounts, as section 2's T1 and T2 figures do. **Decided 2026-12-10:** the founder
approved gating the tipped and seasonal rows in T1 and T2 on the gate run.

**Counts.** A gated group needs at least 400 shortfalls (section 2, item 6; ML-S18).
Under 400, both T1 and T2 fail for that group, with "under 400 shortfalls, so not
passed". This is how I read "a group that ends under 400 counts as not passed". T2's
part (b), the mean error, is not itself a rate of shortfalls. "Too few to judge" (under
100) still prints as the report prints it.

## The tests as the command scores them

| Test | Pass when |
|---|---|
| T1 | In each gated group: at least 400 shortfalls, at least 60% caught 7 days ahead, at most 1.0 false alarm per user per month |
| T2 | In each gated group: at least 400 shortfalls; (a) ETS at the simulation's false-alarm rate catches fewer; (b) the simulation's 14-day mean error is below both ETS's and repeat last week's |
| T3 | Control P10–P90 coverage between 0.75 and 0.85 |
| T4 | (a) Freelance control coverage between 0.75 and 0.85. (b) Freelance mean error on the standard set, seed 42, at most $814 |
| T5 | Every T5a–T5e check row of the replay passes |
| The set can fail | Repeat last week catches under 60% on all forecasts (section 2, item 9) |

## The outcome

The plan's table of results (section 2) is mechanical enough to compute. The command
writes it, and the review records the decision.

- **KILL:** T1 fails on all forecasts or on the control group.
- **ONE RETRY:** T1 fails in another group; or T2, T3 or T4 fails; or the set is too easy.
- **HOLD:** only T5 fails. HOLD also applies when T1–T4 did not all run, because then
  there is no complete gate run (item 10). I read it this way so that a crash in the
  report gives HOLD, not KILL. Section 2 says HOLD is "a defect in the path, not a verdict
  on the forecast". **Decided 2026-12-10:** the founder approved this reading.
- **CONTINUE:** all of T1–T5 pass. The line adds that CONTINUE also needs step 12 and the
  model-risk row, which the command cannot see.

What the command does not model is the retry's second round: "if T1 fails again: KILL",
and a second T2–T4 miss going to the founder. That is the review's call, with both
tables in hand.

## FR-A9: the pinned seed-42 row

FR-A9 asks that a gate number cannot be wrong or altered unnoticed. cross-ml-platform.md
puts it this way: "the Stage A plan's gate command pins the seed-42 row in a test. A moved
digit fails the build". The only seed-42 numbers in the gate are the standard set's,
behind T4b. Every gate run and rehearsal computes them the same way, whatever its seed.
So that is the row pinned. `test_gate.py` runs a tiny rehearsal, which scores the
standard set in full, and checks three things against the printed digits:

- the all-forecasts and freelance lines of the seed-42 table, every column but the last;
- the T4b row;
- the dataset id `gen1.2.0-3bf9e9a2-s42` (generator 1.2.0; `main` now pins
  `gen1.3.0-3bf9e9a2-s42`, see the note under "Measured at real size").

These are today's numbers:

| Standard set, seed 42 | Accounts | Forecasts | Shortfalls | Caught | Share caught (95%) | False alarms / user / month (95%) | P10–P90 coverage (95%) | Mean error | ETS: mean error |
|---|---|---|---|---|---|---|---|---|---|
| All forecasts | 500 | 8,000 | 418 | 387 | 92.6% (90.2–94.8%) | 0.36 (0.32–0.41) | 0.824 (0.817–0.830) | $292 | $595 |
| Freelance | 74 | 1,184 | 70 | 69 | too few to judge | 0.39 (0.26–0.54) | 0.772 (0.753–0.791) | $801 | $957 |

The last column, ETS's mean error, is not pinned. It reads $957 for freelance on the
laptop and $959 in the `test` container. This was first put down to versions, but FR-A3's
lock file (`infra-lock-file.md`) showed the two already ran the same numpy, scipy and
statsmodels. The difference is numpy's linear algebra library: Apple's Accelerate on
macOS, OpenBLAS on Linux. A lock file cannot pin that, so the ETS column stays out of the
pin and gate numbers are stated from the laptop, where the rehearsals ran (below). Every
simulation digit is the same in both.

## Where the gate runs

The gate run and its rehearsals run on the laptop, in `ml/.venv` installed from
`requirements/dev.lock` (FR-A3), into a new, empty folder outside the repo:

```bash
mkdir -p ~/shortfall-gate/seed-N
PYTHONPATH=ml/src ml/.venv/bin/python -m shortfall_ml.eval.gate --seed N --jobs 8 --out ~/shortfall-gate/seed-N
```

A gate run peaks at about 28 GB across 8 jobs (seed 11's rehearsal: 28.4 GB). Docker
Desktop's VM here has 8 GB, so the `gate` service (`docker-compose.yml`: the `test` image
with no network, `GATE_OUT` mounted at `/out`) can run a full gate only after Docker's
memory is raised to 32 GB or more, or with far fewer jobs and a much longer run. It is
not the gate path: rehearsals and the gate run use the laptop command above. For
reference only, the Docker form is:

```bash
GATE_OUT=~/shortfall-gate/seed-N docker compose run --rm gate --seed N --jobs 8
```

Add `--rehearsal` for a development seed. Only ETS figures differ between the two, and
only in the last digit.

T4b passes: $801 against $814. This is the re-measurement that decision 7 asks for
before rehearsal 1.

## Measured at real size: rehearsal on development seed 11

The command, from the repo root on this laptop (18 cores, 48 GB):
`python -m shortfall_ml.eval.gate --seed 11 --rehearsal --jobs 8 --out <tmp>`.
Seed 11 is a development seed, so the run is a rehearsal. The gate set is
`gen1.2.0-7f834f28-s11`, the reference population is `gen1.2.0-6a536f62-s4242`, and the
standard set is `gen1.2.0-3bf9e9a2-s42`. All data is synthetic.

**Note, 2026-12-10: generator version.** The `gen1.2.0-*` ids and the numbers in this file
were measured under generator 1.2.0, and they stay as run. `main` now runs generator 1.3.0
(PR #27, `ml-invented-names.md`), which changed names only: amounts, dates and random
draws are unchanged. `test_gate.py` on `main` pins `gen1.3.0-3bf9e9a2-s42`. Rehearsal 1
on 2026-12-16 (`ml-rehearsal-1.md`) will record the 1.3.0 ids.

**First run: T5 failed, and the outcome would have been HOLD.** T1–T4 and the set check
passed. The replay found two defects in the path, each in 1 forecast out of about 6,585:

1. **The importer.** A late opener's first weekly file in layout L1 held one day only.
   The file is newest first, but all its rows share one date, so the dates show no order.
   The importer kept the file's order, the running balance did not add up, and it asked
   for `--current-balance`. That one participant-week failed T5b, T5c and T5d. The fix,
   in `data/importers.py`: when every row falls on one day and there is a running
   balance, the balance decides the order. A test covers L1 and L4.
2. **The T5e check.** The message's likely low is `p50.min().round(2)`, rounded by numpy.
   The record rounds each day with Python's `round`. At a half cent the two differ by one
   cent: here the record said -3718.51 and the message printed -$3,718, from -3718.50.
   The message was true. The check in `eval/pilot.py` now accepts the value one cent
   either side for these figures. A dollar off still fails, and a test pins both cases.
   `ml-pilot.md` gets a one-line amendment.

Neither fix changes a forecast. Table A is identical.

**Second run, with both fixes:**

| Test | Result |
|---|---|
| T1 | PASS (15 of 15 groups) |
| T2 | PASS (15 of 15 groups) |
| T3 | PASS: control coverage 0.823 (0.819–0.826), 1,595 accounts |
| T4 | PASS: T4a freelance control coverage 0.782 (0.773–0.791), 228 accounts; T4b $801 |
| T5 | PASS: T5a 3,430 of 3,430 files; T5b–T5e 6,585 of 6,585 participant-weeks; 118,808 figures checked |
| The set can fail | PASS: repeat last week caught 25.5% (2,989 of 11,740) |

The outcome line reads "**CONTINUE**: T1–T5 all pass. CONTINUE also needs step 12 and
the model-risk row", marked as a rehearsal that decides nothing. The held-out rows are
in the rehearsal's own table and are not repeated here (7.5).

**Time.** 8 minutes 41 seconds in all (521 seconds).

| Phase | Seconds |
|---|---:|
| Report on 12,000 accounts, three methods, 1,000 paths (T1–T4a) | 326 |
| Standard set, seed 42 (T4b) | 15 |
| Replay of 490 participants and its batch road (T5) | 180 |

**Memory.** The main process peaked at 5.1 GB. The whole process tree peaked at 28.4 GB,
sampled every 5 seconds, during the report, when 8 workers each hold the generated set.
This matches decision 5's "about 29 GB at 8 jobs". In the replay the largest worker
peaked at 5.1 GB. On a smaller machine, `--jobs 4` should about halve the report's peak
(estimate).

## Tests

`ml/tests/test_gate.py` has 17 tests and runs in about 46 seconds locally.

- Each of the 10 barred seeds is refused without `--rehearsal`, before any work starts
  (the scoring and the replay are patched to fail if called).
- A gate run refuses `--n-accounts`, `--panel` and `--dates`. Any run refuses an `--out`
  inside the repo or one that is not empty.
- `synth_gate.yaml` equals the hard config at 12,000 accounts with no seed, on the
  reference population's dates, and shares its dataset id.
- The outcome rule covers KILL, ONE RETRY, HOLD and CONTINUE. Ungated rows decide
  nothing. A missing test counts as failed.
- When the report, the standard set and the replay all stop with an error, the table is
  still written. Every test is FAIL, the outcome is HOLD, and the command exits 1.
- A tiny rehearsal: 120 accounts of the gate config, a 7-person panel on 2 dates, and
  the standard set in full. Its table lists T1 and T2 for all 17 groups, plus T3, T4a,
  T4b, the 10 T5 rows, the set check and the stated-chance row. It names the three
  dataset ids. With under 400 shortfalls in every group, T1 cannot pass. Every output
  carries the rehearsal mark. `report.md` has Table A and Table B.
- The seed-42 row is pinned (FR-A9).

Also new: one importer test (a one-day newest-first file, L1 and L4) and one pilot test
(the one-cent rounding).

The full suite (`ml/tests` and `services/demo/tests`) gives 267 passed locally, and
`ml/tests` in Docker gives 214 passed. A tiny smoke test of the command itself also ran
in the `test` container. It is a smoke test only, not the gate path: rehearsals and the
gate run on the laptop in `ml/.venv` ("Where the gate runs"; stage-a-concierge-forecasts.md,
section 12, the "Where gate numbers are made" row, settled 2026-12-10). The smoke test: `docker compose run --rm test python -m shortfall_ml.eval.gate --seed 11 --rehearsal --jobs 4 --n-accounts 120 --panel 7 --dates 2 --out /tmp/gate_docker`. It wrote the marked table in 302 seconds, most of them on the 500-account standard set, and exited 0. Its T1 and T2 fail on counts, as they must at 120 accounts. T3, T4, T5 and the set check pass. Table A from
`ml/scripts/acceptance_table.py --jobs 8` is identical to step 3's.

## Notes

- **The outcome is computed, not decided.** The plan's four results are mechanical
  enough to write down, so the command prints them. The review records the decision.
- **The two fixes belong to steps 2–4 and 10,** but the rehearsal found them, so they
  are on this branch as their own commit. They can be split into a separate pull request.
- **ETS depends on the environment.** ETS figures can differ in the last digit between
  the laptop and the container (see FR-A9 above). T2 compares the simulation with ETS, so
  the gate run should happen in one stated environment. That environment is the laptop,
  in `ml/.venv`, for both rehearsals and the gate run (stage-a-concierge-forecasts.md,
  section 12, the "Where gate numbers are made" row, settled 2026-12-10).
- **`--out` defaults to a new temporary folder.** The replay already refused a folder
  that is not empty. The gate also refuses any folder inside the repo, so its synthetic
  outputs cannot be committed by accident.
- **The panel's participant-weeks** are 6,585 on seed 11, against 6,682 on seed 1207.
  Late openers join late.
