# Plan: run sheet for gate rehearsal 2 (seed 12, Fri 2026-12-18)

Date: 2026-12-10 · Status: run 2026-12-11 · Docs only: no code, no config

Rehearsal 2 runs the way the gate run will: the same command as the gate run on 2026-12-21,
with `--rehearsal` added, on development seed 12 at gate size, on the laptop. It worked if
`gate.md` is written with a number for every test, the results table below is filled in
next to rehearsal 1's, and the founder can make the go or no-go call for the freeze.

All data is synthetic ([decision 0003](../decisions/0003-synthetic-users-only.md)). A
rehearsal decides nothing. Sources: `stage-a-concierge-forecasts.md` (section 2, 7.5, the
calendar in section 10, the risks in section 12, decision 14), `ml-rehearsal-1.md`,
`ml-gate-run.md`, `ml-gate.md`, draft PR #40 (`ml-freelance-coverage.md`) and
`ml/src/shortfall_ml/eval/gate.py`.

## 1. Goal
Run the gate command, exactly as the gate run will run it but with `--rehearsal`, on seed 12,
on `main` at a clean commit, and fill in the results table below. The number that matters
is the outcome line, read next to rehearsal 1's: the same code on a second seed should give
the same result. If step 9b was merged, T3 and T4a are the numbers to watch.

## 2. Gate in / gate out
- **Gate in.** All of these must be true before the run. Stop if one is not.
  - Rehearsal 1 (seed 11, [ml-rehearsal-1.md](ml-rehearsal-1.md)) is done and its results
    table is filled in. Per the session log, rehearsal 1 is being run early, on 2026-12-11,
    while the laptop is idle, not on 2026-12-16 as its sheet says.
  - The step 9b call has been made from rehearsal 1's T4a (decision 14; 7.2 below).
  - Nothing under `ml/` has changed since rehearsal 1's commit, unless a fix was merged with
    the founder's yes. Each such pull request is listed in the results table (5.1 step 1).
  - The early freeze is in force from 2026-12-10: nothing under `ml/src` or `ml/configs`
    merges without the founder's yes (stage A plan, section 2, item 1).
- **Gate out.** `gate.md`, `gate.json`, `report.md` and `pilot/<dataset id>/` are written,
  and the results table in 7.1 is filled in. That feeds checkpoint 3 of the calendar
  (2026-12-18): "go or no-go for the freeze. Step 9b is in or out".
- **What a rehearsal cannot do:** it cannot KILL, CONTINUE or HOLD the stage. The outcome
  line reads "if this were the gate run (a rehearsal decides nothing)". Only the review on
  2026-12-22 decides, on the gate run of 2026-12-21 ([ml-gate-run.md](ml-gate-run.md)).

### 2.1 The date
The calendar (stage A plan, section 10) puts rehearsal 2 on Fri 2026-12-18. It may run
earlier if rehearsal 1 is clean and no fixes are needed: then there is nothing to wait for,
and the code that runs is the code rehearsal 1 ran. If fixes are in flight, rehearsal 2
waits until the last of them is merged or dropped, and no later than 2026-12-18. The date
it actually ran goes in the results table. Checkpoint 3 stays on 2026-12-18 whatever the
run date.

## 3. Scope
- **In:** one run of the gate command on seed 12 with `--rehearsal`; recording its numbers
  next to rehearsal 1's; confirming the step 9b call; the inputs to checkpoint 3.
- **Out:**
  - Any change to code or config. Fixes found here go to their own pull requests, and each
    needs the founder's yes (the freeze). See 10.1 for what that means this close to the
    tag.
  - The step 9b call itself. Rehearsal 1 makes it; rehearsal 2 confirms it (7.2).
  - The tag (2026-12-19) and the gate run (2026-12-21). They have their own sheet,
    [ml-gate-run.md](ml-gate-run.md).
  - The ML-A4 one-scenario runs. They wait until after the review (decided 2026-12-10).
  - `acceptance_table.py` and Table A. Table A is for accepting steps, not for rehearsals.

## 4. Product
No customer-facing change. The run writes the 490-participant replay and its 28-participant
reading pack, both marked as a rehearsal. The pack the founder reads at checkpoint 3 is
rehearsal 1's, not this one's (10.2).

## 5. Architecture
No new services or folders. The run uses the existing command and writes only outside the
repo.

### 5.1 Before the run
Do each step in order. Stop if one fails. Steps 2 to 6 are the same as rehearsal 1 and the
gate run.

1. **`main` at a clean commit, with nothing under `ml/` changed since rehearsal 1.** In the
   main checkout, with `R1` set to the commit rehearsal 1 recorded:
   ```bash
   cd ~/shortfall && git switch main && git pull --ff-only && git status --porcelain
   git rev-parse --short=12 HEAD
   R1=<rehearsal 1's commit, from ml-rehearsal-1.md 7.1>
   git diff --stat "$R1" HEAD -- ml/
   git log --oneline "$R1"..HEAD -- ml/
   ```
   `git status --porcelain` must print nothing. The gate stamps the commit into `gate.md`
   and `gate.json`, but the stamp does not show uncommitted changes. So a clean tree is the
   only proof that the stamp is the code that ran. Write the commit in the results table.

   `git diff --stat` should print nothing. If it prints anything, every commit that
   `git log` lists must be a fix merged with the founder's yes (step 9b, or a fix from
   rehearsal 1). List each pull request in the results table. If any commit was not merged
   with the founder's yes, stop and tell the founder. Docs-only commits do not show here and
   are allowed.
2. **The laptop, not Docker.** Docker Desktop's VM has 8 GB. The gate peaks at about 28 GB
   at 8 jobs (28.4 GB on seed 11 in `ml-gate.md`). Quit Docker Desktop, so its VM frees its
   memory. Plug in the charger.
3. **The venv.** `ml/.venv`, installed from `requirements/dev.lock` (FR-A3), the same venv
   the gate run will use. Check it:
   ```bash
   ml/.venv/bin/python -c "import shortfall_ml, sys; print(sys.version)"
   ```
4. **Free memory.** The laptop has 48 GB. Close other large apps. Then:
   ```bash
   memory_pressure | tail -1
   ```
   It should read about 65% free or more, which is about 31 GB (estimate: 28 GB peak plus
   room). If it reads less, close more apps. If it still reads less, run with `--jobs 4`
   instead of 8. Results do not depend on `--jobs`. Record the jobs used. If 9b was merged,
   the reference population is 1,200 accounts, not 300; its effect on peak memory at gate
   size has not been measured.
5. **Disk space.** Check there are at least 10 GB free (estimate), and compare with the
   `du -sh` rehearsal 1 recorded:
   ```bash
   df -h ~
   ```
6. **A new, empty output folder outside the repo.** The gate refuses a folder inside the
   repo, or one that is not empty: the set is scored once and nothing is overwritten.
   ```bash
   mkdir -p ~/shortfall-gate/rehearsal-2-seed-12
   ls -A ~/shortfall-gate/rehearsal-2-seed-12   # must print nothing
   ```
   Keep the memory and console logs next to this folder, never inside it.

### 5.2 The command
From the repo root of the main checkout (flags checked against `gate.py`'s `main()`). It is
the gate run's command in `ml-gate-run.md` 5.3, with `--seed 12 --rehearsal` and this
folder:

```bash
cd ~/shortfall && PYTHONPATH=ml/src ml/.venv/bin/python -m shortfall_ml.eval.gate --seed 12 --rehearsal --jobs 8 --out ~/shortfall-gate/rehearsal-2-seed-12 2>&1 | tee ~/shortfall-gate/rehearsal-2-console.log
```

- `--rehearsal` is the only difference from the gate run. Seed 12 is a development seed, so
  the gate refuses it without the flag.
- Do not add `--n-accounts`, `--panel` or `--dates`. Those are for tests and would shrink the
  set. The tee to a log changes nothing in the run.
- The command exits 1 if the report, the standard set or the replay stopped with an error.
  The table is still written, the tests involved read "not run" and FAIL, and the traceback
  is under "Errors" in `gate.md`.
- Do not press Ctrl-C. On the gate run an interrupt counts as a crash; practise the same
  here.
- Expected run time: about 9 minutes (521 seconds on seed 11 in `ml-gate.md`), or what
  rehearsal 1 recorded. If 9b was merged, it may be longer (7.2). Record the start time.

**Peak memory.** As in rehearsal 1. The gate prints only the replay's own peak
(`replay_peak_rss_gb` in `gate.json`). In a second terminal, once the run has started:

```bash
PID=$(pgrep -f 'shortfall_ml.eval.gate --seed 12' | head -1)
PGID=$(ps -o pgid= -p "$PID" | tr -d ' ')
while kill -0 "$PID" 2>/dev/null; do
  ps -A -o pgid=,rss= | awk -v g="$PGID" '$1==g {s+=$2} END {printf "%.1f\n", s/1048576}'
  sleep 5
done > ~/shortfall-gate/rehearsal-2-mem.log
sort -n ~/shortfall-gate/rehearsal-2-mem.log | tail -1    # peak, GB
```

Optional, in a third terminal: `caffeinate -i -w "$PID"` keeps the laptop awake until the
run ends, as on the gate run. It changes nothing in the run.

### 5.3 Outputs
All in `~/shortfall-gate/rehearsal-2-seed-12/`:

| File | What it holds |
|---|---|
| `REHEARSAL` | The rehearsal mark |
| `gate.md` | The one table: result per test, the outcome line, one row per test and group, the seed-42 row, timings |
| `gate.json` | The same, with the commit, dataset ids, timings and `replay_peak_rss_gb`; `"rehearsal": true` |
| `report.md` | The full gate report: Table A and Table B, every group |
| `pilot/<dataset id>/` | The replay's files, `t5.md`, `t5.json` and `pack/reading_pack.md` |

The logs sit next to it: `~/shortfall-gate/rehearsal-2-console.log` and
`~/shortfall-gate/rehearsal-2-mem.log`.

## 6. Data
- **Gate set:** `ml/configs/synth_gate.yaml` with seed 12: 12,000 accounts, 180 days from
  2026-06-01, 16 forecast Thursdays.
- **Expected dataset ids** (estimate, from the seed-11 ids in `ml-rehearsal-1.md`):
  - gate set `gen1.3.0-7f834f28-s12`;
  - reference population `gen1.3.0-6a536f62-s4242`, the same as rehearsal 1. If 9b was
    merged, it changes on purpose to `gen1.3.0-bd64110d-s4242` (PR #40's notes);
  - standard set `gen1.3.0-3bf9e9a2-s42`, the same as rehearsal 1.

  Record the ids `gate.md` actually prints. If the reference population or the standard set
  differs from rehearsal 1's for any reason other than 9b, stop and tell the founder. The
  gate run compares its ids with this rehearsal's (`ml-gate-run.md`, section 6).
- **Retention.** The output folder stays on the laptop until the review on 2026-12-22. It is
  never committed. Nothing from it goes into git but the numbers typed into this file or a
  pull request.

## 7. AI/ML
No model changes. What to record, from `gate.md`:

### 7.1 Results table (filled in 2026-12-11)
The rehearsal 1 column is copied from `ml-rehearsal-1.md` 7.1, for comparison only.

| Item | Rehearsal 2 (seed 12) | Rehearsal 1 (seed 11) |
|---|---|---|
| Date run, and time the command started | 2026-12-11, 06:12:51 UTC | 2026-12-11, 06:03:26 UTC |
| `main` commit (from `git rev-parse`, and as `gate.md` prints it) | `400d6d5cee6e`, both; clean tree (a worktree pinned at that commit) | `400d6d5cee6e`, both; clean tree |
| `ml/` changes since rehearsal 1: pull requests, each with the founder's yes (5.1 step 1) | None (same commit) | — |
| Step 9b: merged or cut (PR #40) | Cut (PR #40 closed) | Cut: T4a 0.782 ≥ 0.77 |
| Outcome line (KILL / ONE RETRY / HOLD / CONTINUE), with its reason | CONTINUE: T1–T5 all pass | CONTINUE: T1–T5 all pass |
| T1 (of 15 groups passed) | 15 of 15 | 15 of 15 |
| T2 (of 15 groups passed) | 15 of 15 | 15 of 15 |
| T3: control coverage (95% interval), accounts | 0.819 (0.816–0.823), 1,621 | 0.823 (0.819–0.826), 1,595 |
| T4a: freelance control coverage (95% interval), accounts | 0.773 (0.764–0.784), 249 | 0.782 (0.773–0.791), 228 |
| T4b: freelance mean error, standard set (line $814) | $801 | $801 |
| T5a / T5b / T5c / T5d / T5e (passed of total) | 3,430/3,430 · 6,702/6,702 · 6,702/6,702 · 6,702/6,702 (+490/490) · 6,702/6,702 (1,519 'until' dates, 0 wrong) | 3,430/3,430 · 6,585/6,585 · 6,585/6,585 · 6,585/6,585 (+490/490) · 6,585/6,585 (1,568 'until' dates, 0 wrong) |
| The set can fail: repeat last week caught (line: under 60%) | 26.2% | 25.5% |
| Lowest T1 group and its share caught | Seasonal (held out), 72.5% (68.8–75.8%) | Seasonal (held out), 70.1% (66.4–73.6%) |
| Tipped and seasonal (held out): T1 share caught, T2 result | 81.7%, 72.5%; T2 PASS, PASS | 81.2%, 70.1%; T2 PASS, PASS |
| Not gated: `cold_start`, `shock_cluster` share caught | 43.1%, 39.4% | 40.4%, 39.7% |
| Run time, total and per phase (seconds) | 533.1: report 331.2, standard set 14.7, replay 187.2 | 528.3: report 326.0, standard set 14.7, replay 187.6 |
| Peak memory: whole tree (sampled), main, largest replay worker (GB) | 27.2, 2.76, 5.02 | 26.5, 2.75, 4.46 |
| `--jobs` used | 8 | 8 |
| Dataset ids: gate set, reference population, standard set | `gen1.3.0-5a4880e9-s12`, `gen1.3.0-6a536f62-s4242`, `gen1.3.0-3bf9e9a2-s42` | `gen1.3.0-7f834f28-s11`, `gen1.3.0-6a536f62-s4242`, `gen1.3.0-3bf9e9a2-s42` |
| Exit code | 0 | 0 |
| `REHEARSAL` file present (yes / no) | yes | yes |
| Output folder size (`du -sh`) | 324 MB | 314 MB |

Also for comparison only: the seed-11 rehearsal in `ml-gate.md` (generator 1.2.0) read
CONTINUE, T3 0.823 (0.819–0.826), T4a 0.782 (0.773–0.791) on 228 accounts, T4b $801, repeat
last week 25.5%, 521 seconds, 28.4 GB.

**Run early, on 2026-12-11**, straight after rehearsal 1, on the same commit and with no
fixes needed. Every test that passed on seed 11 passes on seed 12. T4a is lower, 0.773
(0.764–0.784), still inside its band with its whole interval above 0.75; the 9b call was
rehearsal 1's (7.2). Docker Desktop was left running; the whole-tree peak was 27.2 GB of 48.

A different number on seed 12 is not by itself a fault: it is a second draw of the same
code. What matters is whether a test that passed on seed 11 fails here, or the reverse.

### 7.2 Step 9b: confirm the call
Rehearsal 1 makes the 9b call by decision 14 (decided 2026-12-10), on its T4a point value:
under 0.77 builds 9b; 0.77 or more cuts it. Rehearsal 2 does not make the call again. It
confirms what was decided and records it in the table.

- **If 9b was cut** (draft PR #40 closed unmerged): T4a goes to the gate on its own margin.
  Record T4a and its interval. A seed-12 T4a under 0.77, or under 0.75, does not reopen 9b:
  the deadline for 9b is 2026-12-18 (section 10, "what is cut first"). Bring the number to
  checkpoint 3, where the founder sees the risk it puts on the gate run.
- **If 9b was merged** with the founder's yes: rehearsal 2 is the first gate-size run of it.
  PR #40's notes say the gate's 30-minute bound at 12,000 accounts was not re-measured.
  Record, against PR #40's notes:
  - **T3**, control coverage. On Table A, PR #40 moved it from 0.821 to 0.834, closer to the
    upper line of 0.85. Note whether the gate-size interval reaches 0.85.
  - **T4a**, freelance control coverage. On Table A, PR #40 read 0.792 (0.775–0.808).
  - **Run time**, total and per phase. PR #40 measured the pool and calibration for one new
    date at 3.6 s before and 27.2 s after, on one core: `run.py`'s first forecast of a date
    slows to about 30 s. The gate has 16 forecast dates. Compare the report and replay
    phases with rehearsal 1's. Over 30 minutes is the case in section 12.
  - The new reference population id (section 6).

  If T3 fails, or the run time is over the bound, that comes to the founder at checkpoint 3.
  Undoing 9b is a change under `ml/` and needs the founder's yes like any other.

### 7.3 Held-out rows and Table B
- The gate command has no `--held-out` flag. It always prints every group, held-out ones
  included, and always writes Table B in `report.md`. 7.5 allows this: "rehearsals and the
  gate run print every group".
- **Never pass `--held-out`** to anything as part of this rehearsal. That flag belongs to
  `eval.scenarios` and `acceptance_table.py`.
- Tipped and seasonal are gated in T1 and T2 like any other group (decided 2026-12-10;
  `ml-gate.md`, "How 7.5 reads here"). In a rehearsal a held-out row decides nothing. A
  fail there can prompt only a general fix, accepted on Table A, and it is not tuned
  against. Seasonal is the closest gated group (stage A plan, section 12).

## 8. Compliance and legal
Synthetic data only. No real people, companies, banks or money. Every output carries the
rehearsal mark and the limitation line. See [cross-compliance.md](cross-compliance.md).

## 9. Security and fraud
The threat is a bent gate number (stage A plan, section 9). Controls in this run:
- Seed 12 is a development seed, never a gate seed. The gate refuses it without
  `--rehearsal`.
- The code that runs is rehearsal 1's, plus only fixes merged with the founder's yes, each
  listed (5.1 step 1). Nothing is tuned against seed 12's numbers.
- Nothing is overwritten: a new, empty `--out`.
- Never commit `data/`, CSVs or the output folder. The gate refuses an `--out` inside the
  repo, and `.gitignore` covers `/data/` and `*.csv`. Check `git status` is still clean
  after the run.

## 10. Build steps
| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | Checks in 5.1, including the `ml/` diff against rehearsal 1 | me | S | rehearsal 1 recorded; the 9b call made |
| 2 | The command in 5.2, with memory sampling | me | S | 1 |
| 3 | Fill in 7.1; open a docs-only pull request with the numbers | me | S | 2 |
| 4 | Confirm the 9b call by 7.2; bring the table to checkpoint 3 | me | S | 3 |
| 5 | Go or no-go for the freeze, at checkpoint 3 | you | S | 4; the pack read |

### 10.1 What happens on each outcome
The outcome line is what the gate would say if this were the gate run. It decides nothing.
The decided rules apply as on the gate run (2026-12-10; `ml-gate.md`, "The outcome" and "How
7.5 reads here"): a crash or a test not run gives HOLD, not KILL; tipped and seasonal are
gated in T1 and T2.

| Outcome line | What we do before the tag (2026-12-19) |
|---|---|
| CONTINUE, as rehearsal 1 | Nothing to fix. Go for the freeze is proposed at checkpoint 3 |
| CONTINUE, where rehearsal 1 was not | The fixes after rehearsal 1 worked on a second seed. Go is proposed |
| ONE RETRY | Find the failing test and group, and whether it failed on seed 11 too. A general fix needs its own pull request, accepted on Table A, with the founder's yes. A held-out row alone prompts only a general fix. A T4a fail is not the 9b case any more (7.2): it is a risk for the gate run, shown at checkpoint 3 |
| HOLD (a T5 fail, a test not run, or a crash) | A defect in the path. Find it in `t5.md` or "Errors", fix it in its own pull request with the founder's yes. If the laptop crashed with no code at fault, record the phase reached and the last memory reading, and bring it to the founder |
| KILL (T1 fails on all forecasts or control) | Not expected. Stop and bring the table to the founder the same day |

A fix merged after rehearsal 2 goes into the tag without a gate-size run of its own, unless
another rehearsal runs. See section 13.

### 10.2 Checkpoint 3 (2026-12-18)
**Go, decided 2026-12-11** by the founder, early: both rehearsals read CONTINUE, step 9b is
cut and the pack was read with nothing wrong found. Rehearsal 2's commit, for the tag
comparison below, is `400d6d5`. The tag still needs the founder's yes on 2026-12-19.

- **Go or no-go for the freeze.** The founder decides, on rehearsal 1's and rehearsal 2's
  tables side by side, with step 9b recorded in or out.
- **The pack.** The founder reads the reading pack (75 minutes) built from rehearsal 1's
  panel: `~/shortfall-gate/rehearsal-1-seed-11/pilot/<dataset id>/pack/reading_pack.md`, 28
  participants, the first 4 of each income type by id (`ml-rehearsal-1.md`, 10.2). A wrong
  line found there uses the spare day (stage A plan, section 10, "where this is tight").
  Rehearsal 2's own pack is kept until the review, for comparison only.
  **Read 2026-12-11**, early, by the founder: nothing wrong found.
- **Go** leads to the tag on 2026-12-19, cut from `main`. Record rehearsal 2's commit so the
  tag can be compared with it: `git diff --stat <rehearsal 2 commit> stage-a-v0.2 -- ml/`
  should print nothing.
- **No-go** comes back to the founder with what is missing. The review date, 2026-12-22,
  does not move (stage A plan, section 10).

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Laptop time | about 10 minutes, plus checks; more if 9b was merged | — | `ml-gate.md` (521 seconds); PR #40's notes |
| Disk | under 10 GB, until 2026-12-22 | — | estimate |
| Your time | the pack (75 minutes) and checkpoint 3 | — | stage A plan, section 10 |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| T4a sits near its line: 0.782 (0.773–0.791) on seed 11 in `ml-gate.md` | Seed 12 can read under 0.77, or under 0.75, by chance | Nothing here: 9b's call is rehearsal 1's. Record the interval and show it at checkpoint 3 | 2026-12-18 |
| If 9b was merged, T3 moves toward its upper line (0.834 on Table A, line 0.85) | T3 can fail at gate size | T3 and its interval in 7.1 | 2026-12-18 |
| If 9b was merged, run time at gate size is not measured (first forecast of a date about 30 s) | The report could pass 30 minutes; section 10 says both roads would then drop to 500 paths, a code change under the freeze | Run time per phase in 7.1 | 2026-12-18 |
| Memory runs out at 8 jobs | The run stops; the tests read "not run": HOLD | 5.1 step 4; fall back to `--jobs 4` | 2026-12-18 |
| Something under `ml/` changed since rehearsal 1 without the founder's yes | The rehearsal does not run the code the tag will hold | 5.1 step 1; stop and tell the founder | Before the run |
| A fix merges after rehearsal 2 | It reaches the gate run with no gate-size rehearsal | Founder's decision (section 13) | 2026-12-18 |
| Rehearsal 1 ran early (2026-12-11), so rehearsal 2 may too | — | Settled by 2.1: it may run early if rehearsal 1 is clean and no fixes are needed | Settled |

## 13. Decisions needed from you
- [ ] **If a fix under `ml/` merges after rehearsal 2, does another rehearsal run before
      the tag?** Proposed: yes, one more rehearsal on development seed 13, the same command
      with a new folder, before the tag on 2026-12-19, if time allows. Otherwise the fix
      goes into the tag with only its Table A acceptance, and that is recorded at
      checkpoint 3. Due 2026-12-18, at checkpoint 3.
