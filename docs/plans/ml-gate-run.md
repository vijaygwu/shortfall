# Plan: run sheet for the Stage A gate run (Mon 2026-12-21)

Date: 2026-12-10 · Status: draft · Docs only: no code, no config

The gate run runs the gate command once, at tag `stage-a-v0.2`, on a fresh seed the founder
picks that day. It worked if `gate.md` is written with a number for every test and the
results table below is filled in. The outcome line is what the review on 2026-12-22 records.

All data is synthetic ([decision 0003](../decisions/0003-synthetic-users-only.md)). Sources:
`stage-a-concierge-forecasts.md` (section 2, 7.5, the calendar in section 10, the risks in
section 12, decisions 1 and 5), `ml-gate.md`, `ml-rehearsal-1.md` and
`ml/src/shortfall_ml/eval/gate.py`.

## 1. Goal
Run the gate command once, without `--rehearsal`, at the tag's commit, on the founder's
seed, and fill in the results table below. The one number that matters is the outcome
line: KILL, ONE RETRY, HOLD or CONTINUE, with its reason.

## 2. Gate in / gate out
- **Gate in.** All of these must be true before the seed is picked. Stop if one is not.
  - Tag `stage-a-v0.2` exists, approved by the founder on 2026-12-19 (calendar, section 10).
  - The checkout is at the tag's commit, detached, with a clean tree (5.1 step 1).
  - Nothing under `ml/` has merged since the tag (stage A plan, section 2, item 1). Docs-only
    pull requests may have moved `main` past the tag. That is allowed. The run uses the tag.
  - Rehearsal 1 (2026-12-16, seed 11, [ml-rehearsal-1.md](ml-rehearsal-1.md)) and rehearsal
    2 (2026-12-18, seed 12) are done, and their numbers are recorded.
  - The freeze is in force: nothing under `ml/` merges between the tag and the review.
- **Gate out.** `gate.md`, `gate.json`, `report.md` and `pilot/<dataset id>/` are written.
  The results table in 7.1 is filled in on 2026-12-21. That is the calendar's checkpoint
  for 2026-12-21: "the gate table".
- **Kill / continue.** The command computes the outcome. It does not decide it. The review
  on 2026-12-22 records the decision in step 13 (section 10.1 below).

## 3. Scope
- **In:** picking and recording the seed; one run of the gate command; recording its
  numbers; handing them to the step 13 review record.
- **Out:**
  - Any change to code or config. The freeze is in force.
  - The security review of 2026-12-21 (section 9 of the stage A plan). It runs the same day
    and goes into the same review record, but not from this sheet.
  - The review itself (2026-12-22) and its record,
    [docs/decisions/0004-stage-a-review.md](../decisions/0004-stage-a-review.md).
  - The ML-A4 one-scenario runs. They wait until after the review (decided 2026-12-10).
  - `acceptance_table.py` and Table A. Table A is for accepting steps, not for the gate.

## 4. Product
No customer-facing change. The run writes the 490-participant replay and its reading pack.
They carry no rehearsal mark: this is the gate run.

## 5. Architecture
No new services or folders. The run uses the existing command and writes only outside the
repo.

### 5.1 Before the run
Do each step in order. Stop if one fails. Steps 2 to 6 are the same as rehearsal 1.

1. **The checkout at the tag, detached and clean.** In the main checkout:
   ```bash
   cd ~/shortfall && git fetch --tags origin && git status --porcelain
   git switch --detach stage-a-v0.2
   git status --porcelain                              # must print nothing
   git rev-parse --short=12 HEAD                       # the commit that runs
   git rev-parse --short=12 'stage-a-v0.2^{commit}'    # must print the same
   git diff --stat stage-a-v0.2 origin/main -- ml/     # must print nothing
   ```
   The gate stamps the commit into `gate.md` and `gate.json`, but not the tag's name and not
   uncommitted changes. So a clean tree at the tag's commit is the only proof that the
   stamp is the tagged code. Write the tag and the commit in the results table. If the last
   line prints anything, something under `ml/` merged after the tag: stop and tell the
   founder.
2. **The laptop, not Docker.** Docker Desktop's VM has 8 GB. The gate peaks at about 28 GB
   at 8 jobs (28.4 GB on seed 11 in `ml-gate.md`). Quit Docker Desktop, so its VM frees its
   memory. Plug in the charger.
3. **The venv.** `ml/.venv`, installed from `requirements/dev.lock` (FR-A3), as rehearsal 2
   used it. Check it:
   ```bash
   ml/.venv/bin/python -c "import shortfall_ml, sys; print(sys.version)"
   ```
4. **Free memory.** The laptop has 48 GB. Close other large apps. Then:
   ```bash
   memory_pressure | tail -1
   ```
   It should read about 65% free or more, which is about 31 GB (estimate: 28 GB peak plus
   room). If it reads less, close more apps. If it still reads less, run with `--jobs 4`
   instead of 8. Results do not depend on `--jobs`. Record the jobs used.
5. **Disk space.** Check there are at least 10 GB free (estimate), and compare with the
   `du -sh` the rehearsals recorded:
   ```bash
   df -h ~
   ```
6. **A new, empty output folder outside the repo.** The gate refuses a folder inside the
   repo, or one that is not empty: the set is scored once and nothing is overwritten. Make
   it after the seed is picked (5.2), so its name carries the seed:
   ```bash
   SEED=<the founder's seed>
   mkdir -p ~/shortfall-gate/gate-run-seed-$SEED
   ls -A ~/shortfall-gate/gate-run-seed-$SEED   # must print nothing
   ```
   Keep the memory and console logs next to this folder, never inside it.

### 5.2 Picking the seed
- **Who and when.** The founder picks the seed on 2026-12-21, after the tag (stage A plan,
  section 2, item 2; ML-A2, ML-S15). Not before 5.1 step 1 has passed.
- **What it may not be.** `gate.py` refuses ten seeds without `--rehearsal`: 42 (standard
  set), 4242 (reference population), 1207 and 11–17 (development seeds). It also refuses a
  negative seed. A seed is a non-negative integer.
- **Fresh and used once.** The seed has never been used to generate a set in this project,
  and it is used for this one run only (item 5). A quick check, which looks at no data:
  `git grep -n -w "$SEED"` at the tag. If it finds the number used as a seed anywhere, pick
  another. A refusal by the gate (a barred seed) means nothing ran: pick another.
- **How it is picked.** Suggested: the founder picks it without looking at any data or
  output, rehearsals included. No seed is tried first, and nothing is tuned after it is
  known. This sheet proposes no seed.
- **How it is recorded.** Before the run starts, the founder writes down the seed and the
  time it was picked (date, hour and minute, time zone). I copy both into the results table
  and start the command only after that. The start time of the command goes in the table
  too, so the order shows.

### 5.3 The command
From the repo root of the main checkout, detached at the tag (flags checked against
`gate.py`'s `main()`):

```bash
cd ~/shortfall && PYTHONPATH=ml/src ml/.venv/bin/python -m shortfall_ml.eval.gate --seed "$SEED" --jobs 8 --out ~/shortfall-gate/gate-run-seed-$SEED 2>&1 | tee ~/shortfall-gate/gate-run-console.log
```

- **No `--rehearsal`.** This is the gate run. Without the flag, the outputs carry no
  rehearsal mark, and `gate.md` is titled "Stage A gate table (synthetic data)".
- Do not add `--n-accounts`, `--panel` or `--dates`. A gate run refuses them.
- Every refusal (a barred seed, a test-only flag, a bad folder) happens before any work
  starts. A refused command is not a run.
- The command exits 1 if the report, the standard set or the replay stopped with an error.
  The table is still written, the tests involved read "not run" and FAIL, and the traceback
  is under "Errors" in `gate.md`.
- Do not press Ctrl-C. An interrupt stops the run with no table. It counts as a crash
  (10.3).
- Expected run time: about 9 minutes (521 seconds on seed 11 in `ml-gate.md`). Compare with
  rehearsals 1 and 2.

**Peak memory.** As in rehearsal 1. The gate prints only the replay's own peak
(`replay_peak_rss_gb` in `gate.json`). In a second terminal, once the run has started:

```bash
PID=$(pgrep -f "shortfall_ml.eval.gate --seed $SEED" | head -1)
PGID=$(ps -o pgid= -p "$PID" | tr -d ' ')
while kill -0 "$PID" 2>/dev/null; do
  ps -A -o pgid=,rss= | awk -v g="$PGID" '$1==g {s+=$2} END {printf "%.1f\n", s/1048576}'
  sleep 5
done > ~/shortfall-gate/gate-run-mem.log
sort -n ~/shortfall-gate/gate-run-mem.log | tail -1    # peak, GB
```

Optional, in a third terminal: `caffeinate -i -w "$PID"` keeps the laptop awake until the
run ends. It changes nothing in the run.

### 5.4 Outputs
All in `~/shortfall-gate/gate-run-seed-<seed>/`:

| File | What it holds |
|---|---|
| `gate.md` | The one table: result per test, the outcome line, one row per test and group, the seed-42 row, timings |
| `gate.json` | The same, with the commit, dataset ids, timings and `replay_peak_rss_gb`; `"rehearsal": false` |
| `report.md` | The full gate report: Table A and Table B, every group |
| `pilot/<dataset id>/` | The replay's files, `t5.md`, `t5.json` and `pack/reading_pack.md` |

There must be no `REHEARSAL` file. If there is one, the run was a rehearsal: it decides
nothing.

## 6. Data
- **Gate set:** `ml/configs/synth_gate.yaml` with the founder's seed: 12,000 accounts, 180
  days from 2026-06-01, 16 forecast Thursdays. The config leaves its seed empty; the
  command gives it.
- **Dataset ids.** The gate set's id is new: `gen1.3.0-7f834f28-s<seed>` (estimate, from
  the seed-11 id). The reference population and the standard set should read as in the
  rehearsals: `gen1.3.0-6a536f62-s4242` and `gen1.3.0-3bf9e9a2-s42`. Record the ids
  `gate.md` prints. If the last two differ from rehearsal 2's, stop and tell the founder.
- **Retention.** The output folder stays on the laptop until step 13 merges. It is never
  committed. Nothing from it goes into git but the numbers typed into the review record or
  a pull request.

## 7. AI/ML
No model changes. What to record, from `gate.md`:

### 7.1 Results table (fill in on 2026-12-21)

| Item | Value |
|---|---|
| Seed | |
| Time the seed was picked (written down by the founder, before the run) | |
| Time the command started | |
| Tag, and its commit (`git rev-parse`, and as `gate.md` prints it) | `stage-a-v0.2`, |
| Outcome line (KILL / ONE RETRY / HOLD / CONTINUE), with its reason | |
| T1 (of 15 groups passed) | |
| T2 (of 15 groups passed) | |
| T3: control coverage (95% interval), accounts | |
| T4a: freelance control coverage (95% interval), accounts | |
| T4b: freelance mean error, standard set (line $814) | |
| T5a / T5b / T5c / T5d / T5e (passed of total) | |
| The set can fail: repeat last week caught (line: under 60%) | |
| Lowest T1 group and its share caught | |
| Tipped and seasonal (held out): T1 share caught, T2 result | |
| Not gated: `cold_start`, `shock_cluster` share caught | |
| Run time, total and per phase (seconds) | |
| Peak memory: whole tree (sampled), main, largest replay worker (GB) | |
| `--jobs` used | |
| Dataset ids: gate set, reference population, standard set | |
| Exit code | |
| No `REHEARSAL` file (yes / no) | |
| Output folder size (`du -sh`) | |

For comparison only: rehearsal 1 and rehearsal 2 as recorded. A rehearsal number is never
a reason to question or re-run the gate number.

### 7.2 Held-out rows and Table B
- The gate command has no `--held-out` flag. It always prints every group, held-out ones
  included, and always writes Table B in `report.md`. 7.5 allows this: "rehearsals and the
  gate run print every group".
- **Never pass `--held-out`** to anything as part of this run. That flag belongs to
  `eval.scenarios` and `acceptance_table.py`.
- Tipped and seasonal are gated in T1 and T2 like any other group (decided 2026-12-10;
  `ml-gate.md`, "How 7.5 reads here"). Seasonal is the closest gated group (stage A plan,
  section 12).

## 8. Compliance and legal
Synthetic data only. No real people, companies, banks or money. Every output carries the
limitation line. See [cross-compliance.md](cross-compliance.md).

## 9. Security and fraud
The threat is a bent gate number: tuned on the gate seed, the generator edited to pass, or
re-run until it passes (stage A plan, section 9). Controls in this run:
- The founder picks the seed after the tag, without looking at data. It is written down,
  with the time, before the run.
- One run. The gate refuses the ten seeds already used, except as a marked rehearsal.
- The run is at the tag's commit, with a clean tree. `gate.md` prints the commit and the
  dataset ids.
- Nothing is overwritten: a new, empty `--out`.
- Never commit `data/`, CSVs or the output folder. The gate refuses an `--out` inside the
  repo, and `.gitignore` covers `/data/` and `*.csv`. Check `git status` is still clean
  after the run.

## 10. Build steps
| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | Checks in 5.1, steps 1 to 5 | me | S | the tag |
| 2 | Pick the seed; write it down with the time | you | S | 1 |
| 3 | 5.1 step 6, then the command in 5.3, with memory sampling | me | S | 2 |
| 4 | Fill in 7.1; copy the numbers into the step 13 review record | me | S | 3 |
| 5 | Switch the checkout back to `main`; check `git status` is clean | me | S | 4 |

### 10.1 What happens on each outcome
The outcome line is computed by `gate.py` from the stage A plan's table of results (section
2). The review on 2026-12-22 records the decision. The plan's rows, quoted:

| Outcome line | When | What we do (stage A plan, section 2) |
|---|---|---|
| CONTINUE | T1–T5 all pass | "**CONTINUE**, once step 12 and the model-risk row are in; if one is missing, the day it lands." Stage B's gate in is met. Its day 0 is the day you declare CONTINUE. Step 13 records the gate table |
| KILL | T1 fails on all forecasts or on the control group | "The memo's rule: change direction." Stage B does not start. A decision record says which number failed and on which dataset. Next comes a new memo, on synthetic data. The generator, importer and gate harness are kept |
| ONE RETRY | T1 fails in another group; or T2, T3 or T4 fails; or the set is too easy (repeat last week catches 60% or more, item 9) | Fixes until 2026-12-31. Tag `stage-a-v0.3` on 2027-01-02. One gate run on 2027-01-04, on a new seed you pick that day. Review on 2027-01-05. If T1 fails again: KILL. If only T2, T3 or T4 fails again, it comes to you with the numbers: carry it into Stage B as a named known failure, or KILL |
| HOLD | Only T5 fails, or no complete gate run happened | "A defect in the path, not a verdict on the forecast." Stage B stays closed. The defect is fixed and T5 runs again on the same seed. If the fix touches forecast code, the whole gate runs again on a new seed. Still open on 2027-01-05: it comes to you, for more time or KILL |

The decided rules (2026-12-10; `ml-gate.md`, "The outcome" and "How 7.5 reads here"):
- **A crash or a test not run gives HOLD, not KILL.** If the report or the standard set
  stops, T1–T4 did not all run, so there is no complete gate run (item 10). The outcome is
  HOLD even if a T1 row reads FAIL. If only the replay stops, T5 reads "not run" and fails:
  HOLD, unless T1–T4 already give KILL or ONE RETRY.
- **Tipped and seasonal are gated in T1 and T2.** A held-out row that fails is a T1 or T2
  fail like any other: ONE RETRY, with only general fixes allowed.
- **CONTINUE needs more than the command can see.** The line reads "T1–T5 all pass.
  CONTINUE also needs step 12 and the model-risk row". Step 12 is merged (PR #23). The
  model-risk row (section 8 of the stage A plan) is checked in the review record.
- The command does not model the retry's second round. That is the review's call.

### 10.2 Hand-off to the review on 2026-12-22
- The outputs feed step 13, the review record:
  [docs/decisions/0004-stage-a-review.md](../decisions/0004-stage-a-review.md). It gets the
  results table, the outcome line, the gate table's rows as typed numbers, and the dataset
  ids.
- Nothing from the output folder is committed. Only numbers typed into the review record
  or a pull request go into git. The folder is deleted once step 13 merges.
- The founder reads the review record on 2026-12-22 and decides.

### 10.3 If the run fails or the laptop crashes
- **A failed run is never re-run on the same seed to get a better number.** One run (item
  5). A second run happens only under ONE RETRY, on a new seed, on 2027-01-04.
- **The command stops with an error.** The table is still written, with "not run" rows and
  the traceback. Record it as it is. The outcome is what the line says, usually HOLD.
- **The laptop crashes mid-run, or the run is interrupted.** No table is written. That is
  "no gate run happened": HOLD, by the decided rule. Record the seed, the times, the phase
  reached (from the console log) and the last memory reading. Do not start again on my
  own. The plan's HOLD row covers re-running T5 on the same seed after a fix, and the whole
  gate on a new seed when the fix touches forecast code. It does not say what follows a
  crash with no code at fault. That comes to the founder (section 13).
- Keep the partial folder and the logs until the review. Never reuse the folder.

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Laptop time | about 10 minutes, plus checks | — | `ml-gate.md` (521 seconds) |
| Disk | under 10 GB, until step 13 merges | — | estimate |
| Your time | about 10 minutes to pick and write down the seed | — | estimate |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| T4a sits near its line: 0.782 (0.773–0.791) at gate size on seed 11 | T4a can fail on the gate seed by chance: ONE RETRY | Nothing now: the gate seed decides. Record the interval | 2026-12-21 |
| Seasonal is the closest gated group, and it is held out | A T1 fail there is ONE RETRY, with only general fixes | The gate run | 2026-12-21 |
| Memory runs out at 8 jobs | The run stops: HOLD | 5.1 step 4; fall back to `--jobs 4` | 2026-12-21 |
| The laptop crashes or sleeps mid-run | No table: HOLD | Charger, `caffeinate`, the checks in 5.1; 10.3 | 2026-12-21 |
| `main` has moved past the tag with docs-only commits | The stamp in `gate.md` differs from `main`'s head | Run at the tag (5.1 step 1). Record the tag's commit, not `main`'s | 2026-12-21 |
| The crash-gives-HOLD and held-out-gated rules are decided, but `ml-gate.md` words them as the builder's reading, with no date | A reader finds no record of the decision | One line in `ml-gate.md` or the stage A plan's decisions list, docs only | 2026-12-21 |
| What follows a crash with no code at fault | The HOLD row does not say whether the whole gate re-runs, and on which seed | Founder's decision (section 13) | 2026-12-21 |

## 13. Decisions needed from you
- [ ] **After a crash with no table and no code at fault, what runs next?** Proposed: you
      pick a new fresh seed the same way (5.2), the first seed and the crash are recorded,
      and the gate runs once more on 2026-12-21 if time allows. Otherwise HOLD stands for
      the review. Due 2026-12-21, before the run.
