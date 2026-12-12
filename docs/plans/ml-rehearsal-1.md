# Plan: run sheet for gate rehearsal 1 (seed 11, Wed 2026-12-16)

Date: 2026-12-10 · Status: run 2026-12-11 · Docs only: no code, no config

Rehearsal 1 runs the gate command once on development seed 11 at gate size, on the laptop.
It worked if `gate.md` is written with a number for every test, and we know one thing for
step 9b: does freelance control coverage (T4a) read under 0.77?

All data is synthetic ([decision 0003](../decisions/0003-synthetic-users-only.md)). A
rehearsal decides nothing. Sources: `stage-a-concierge-forecasts.md` (section 2, 7.5, the
calendar in section 10, the risks in section 12, decision 14), `ml-gate.md` and
`ml/src/shortfall_ml/eval/gate.py`.

## 1. Goal
Run the gate command, as the gate run on 2026-12-21 will run it, on seed 11, and fill in the
results table below. The number that settles step 9b is T4a, freelance control coverage:
under 0.77 means build 9b; 0.77 or more means cut it.

## 2. Gate in / gate out
- **Gate in:** steps 8, 9a, 10 and 11 are on `main` (PRs #17, #14, #24, #25). The early
  freeze is in force from 2026-12-10: nothing under `ml/src` or `ml/configs` merges without
  the founder's yes (stage A plan, section 2, item 1).
- **Gate out:** `gate.md`, `gate.json`, `report.md` and `pilot/<dataset id>/` are written,
  and the results table below is filled in on 2026-12-16. That is checkpoint 2 of the
  calendar: "every test has a number at gate size".
- **What a rehearsal cannot do:** it cannot KILL, CONTINUE or HOLD the stage. The outcome
  line reads "if this were the gate run (a rehearsal decides nothing)". Only the review on
  2026-12-22 decides, on the gate run of 2026-12-21.

## 3. Scope
- **In:** one run of the gate command on seed 11 with `--rehearsal`; recording its numbers;
  the step 9b call; the panel that the reading pack is built from.
- **Out:**
  - Any change to code or config. Fixes found here go to their own pull requests, and each
    needs the founder's yes (the freeze).
  - Rehearsal 2 (2026-12-18, seed 12) and the gate run (2026-12-21). They get their own
    run sheets or the review record.
  - The one-scenario runs of ML-A4. 7.5 says they run at rehearsal 1, but no config or flag
    for them exists, and writing one would touch `ml/configs` (section 12).
  - `acceptance_table.py` and Table A. Table A is for accepting steps, not for rehearsals.

## 4. Product
No customer-facing change. The run writes the 28-participant reading pack
(`pilot/<dataset id>/pack/reading_pack.md`) that the founder reads on 2026-12-18. It is
marked as a rehearsal.

## 5. Architecture
No new services or folders. The run uses the existing command and writes only outside the
repo.

### 5.1 Before the run
Do each step in order. Stop if one fails.

1. **`main` at a known commit.** In the main checkout:
   ```bash
   cd ~/shortfall && git switch main && git pull --ff-only && git status --porcelain
   git rev-parse --short=12 HEAD
   ```
   `git status --porcelain` must print nothing. The gate stamps the commit into `gate.md`
   and `gate.json`, but the stamp does not show uncommitted changes. So a clean tree is the
   only proof that the stamp is the code that ran. Write the commit in the results table.
2. **The laptop, not Docker.** Docker Desktop's VM has 8 GB. The gate peaks at about 28 GB
   at 8 jobs (28.4 GB on seed 11 in `ml-gate.md`). Quit Docker Desktop, so its VM frees
   its memory.
3. **The venv.** `ml/.venv`, installed from `requirements/dev.lock` (FR-A3). Check it:
   ```bash
   ml/.venv/bin/python -c "import shortfall_ml, sys; print(sys.version)"
   ```
4. **Free memory.** The laptop has 48 GB. Close other large apps. Then:
   ```bash
   memory_pressure | tail -1
   ```
   It should read about 65% free or more, which is about 31 GB (estimate: 28 GB peak plus
   room). If it reads less, close more apps. If it still reads less, run with `--jobs 4`
   instead of 8. That should about halve the report's peak (estimate, `ml-gate.md`), takes
   longer, and gives the same results: they do not depend on `--jobs`. Record the jobs used.
5. **Disk space for the output folder.** The replay writes 3,430 export files plus the
   records and the pack. The size has not been measured. Check there are at least 10 GB
   free (estimate):
   ```bash
   df -h ~
   ```
6. **A new, empty output folder outside the repo.** The gate refuses a folder inside the
   repo, or one that is not empty: the set is scored once and nothing is overwritten.
   ```bash
   mkdir -p ~/shortfall-gate/rehearsal-1-seed-11
   ls -A ~/shortfall-gate/rehearsal-1-seed-11   # must print nothing
   ```
   Keep the memory and console logs next to this folder, never inside it.

### 5.2 The command
From the repo root of the main checkout (flags checked against `gate.py`'s `main()`):

```bash
cd ~/shortfall && PYTHONPATH=ml/src ml/.venv/bin/python -m shortfall_ml.eval.gate --seed 11 --rehearsal --jobs 8 --out ~/shortfall-gate/rehearsal-1-seed-11 2>&1 | tee ~/shortfall-gate/rehearsal-1-console.log
```

- `--rehearsal` is needed: seed 11 is a development seed, so the gate refuses it without
  the flag.
- Do not add `--n-accounts`, `--panel` or `--dates`. Those are for tests and would shrink the
  set. The tee to a log is optional and changes nothing in the run.
- The command exits 1 if the report, the standard set or the replay stopped with an error.
  The table is still written, the tests involved read "not run" and FAIL, and the traceback
  is under "Errors" in `gate.md`.
- Expected run time: about 9 minutes (521 seconds on seed 11 in `ml-gate.md`: 326 report,
  15 standard set, 180 replay).

**Peak memory.** The gate prints only the replay's own peak (`replay_peak_rss_gb` in
`gate.json`). The whole-tree peak comes from sampling, every 5 seconds, as `ml-gate.md`
did. In a second terminal, once the run has started:

```bash
PID=$(pgrep -f 'shortfall_ml.eval.gate --seed 11' | head -1)
PGID=$(ps -o pgid= -p "$PID" | tr -d ' ')
while kill -0 "$PID" 2>/dev/null; do
  ps -A -o pgid=,rss= | awk -v g="$PGID" '$1==g {s+=$2} END {printf "%.1f\n", s/1048576}'
  sleep 5
done > ~/shortfall-gate/rehearsal-1-mem.log
sort -n ~/shortfall-gate/rehearsal-1-mem.log | tail -1    # peak, GB
```

### 5.3 Outputs
All in `~/shortfall-gate/rehearsal-1-seed-11/`:

| File | What it holds |
|---|---|
| `REHEARSAL` | The rehearsal mark |
| `gate.md` | The one table: result per test, the outcome line, one row per test and group, the seed-42 row, timings |
| `gate.json` | The same, with the commit, dataset ids, timings and `replay_peak_rss_gb` |
| `report.md` | The full gate report: Table A and Table B, every group |
| `pilot/<dataset id>/` | The replay's files, `t5.md`, `t5.json` and `pack/reading_pack.md` |

## 6. Data
- **Gate set:** `ml/configs/synth_gate.yaml` with seed 11: 12,000 accounts, 180 days from
  2026-06-01, 16 forecast Thursdays.
- **Expected dataset ids** (estimate: `ml-gate.md` recorded them under generator 1.2.0;
  `main` now runs generator 1.3.0, and `ml-invented-names.md` changed only names):
  gate set `gen1.3.0-7f834f28-s11`, reference population `gen1.3.0-6a536f62-s4242`,
  standard set `gen1.3.0-3bf9e9a2-s42`. Record the ids `gate.md` actually prints.
- **Retention.** The output folder stays on the laptop until the review on 2026-12-22. It is
  never committed. Nothing from it goes into git but the numbers typed into this file or a
  pull request.

## 7. AI/ML
No model changes. What to record, from `gate.md`:

### 7.1 Results table (filled in 2026-12-11)

| Item | Value |
|---|---|
| Outcome line (KILL / ONE RETRY / HOLD / CONTINUE), with its reason | CONTINUE: T1–T5 all pass (a rehearsal decides nothing) |
| T1 (of 15 groups passed) | 15 of 15 |
| T2 (of 15 groups passed) | 15 of 15 |
| T3: control coverage (95% interval), accounts | 0.823 (0.819–0.826), 1,595 accounts |
| T4a: freelance control coverage (95% interval), accounts | 0.782 (0.773–0.791), 228 accounts |
| T4b: freelance mean error, standard set (line $814) | $801 |
| T5a / T5b / T5c / T5d / T5e (passed of total) | 3,430/3,430 · 6,585/6,585 · 6,585/6,585 · 6,585/6,585 (+490/490 full-history) · 6,585/6,585 (1,568 'until' dates, 0 wrong) |
| The set can fail: repeat last week caught (line: under 60%) | 25.5% (2,989 of 11,740) |
| Lowest T1 group and its share caught | Seasonal (held out), 70.1% (66.4–73.6%) |
| Not gated: `cold_start`, `shock_cluster` share caught | 40.4%, 39.7% |
| Run time, total and per phase (seconds) | 528.3: report 326.0, standard set 14.7, replay 187.6 |
| Peak memory: whole tree (sampled), main, largest replay worker (GB) | 26.5 (sampled every 5 s), 2.75, 4.46 |
| `--jobs` used | 8 |
| `main` commit (from `git rev-parse`, and as `gate.md` prints it) | `400d6d5cee6e`, both; clean tree |
| Dataset ids: gate set, reference population, standard set | `gen1.3.0-7f834f28-s11`, `gen1.3.0-6a536f62-s4242`, `gen1.3.0-3bf9e9a2-s42` |
| Exit code | 0 |
| Output folder size (`du -sh`) | 314 MB |

**Run early, on 2026-12-11** (06:03–06:12 UTC), while the laptop was idle, instead of
2026-12-16: the code was already frozen, so it is the same code. Docker Desktop was left
running (memory read 89% free before the start); the whole-tree peak was 26.5 GB of 48.
The pack is at `pilot/<dataset id>/pack/reading_pack.md` in the output folder, which stays
on the laptop.

**Pack read 2026-12-11**, early, by the founder: nothing wrong found. The spare day
(2026-12-20) is not needed for it.

**Step 9b: cut** (7.2). T4a reads 0.782, at or above 0.77. Draft PR #40 is closed; its
branch is kept on GitHub, and `ml-freelance-coverage.md` stays on that branch only.

For comparison only: the seed-11 rehearsal in `ml-gate.md` (generator 1.2.0) read CONTINUE,
T3 0.823 (0.819–0.826), T4a 0.782 (0.773–0.791) on 228 accounts, T4b $801, repeat last week
25.5%, 521 seconds, 28.4 GB.

### 7.2 Step 9b: the rule, as decided
Decision 14 (decided 2026-12-10):

- **If T4a reads under 0.77:** build step 9b.
- **If T4a reads 0.77 or more:** step 9b is cut. The freeze happens without it, and T4a goes
  to the gate on its own margin.

Read the point value, not the interval, as decision 14 states it. Write both in the table.

If 9b is built:
- It touches `ml/src`, so it needs the founder's yes to merge (the freeze).
- Its line (step 9b row): freelance control coverage on Table A at 0.77 or more, with T3 in
  its band and T1 at 13 of 13.
- Three tries have failed (7.4, finding 13). The next idea to try is a calibration pool
  larger than 300 accounts.
- It must be merged by 2026-12-18, or the freeze happens without it (section 10, "what is
  cut first"). Checkpoint 3 on 2026-12-18 records it in or out.

### 7.3 Held-out rows and Table B
- The gate command has no `--held-out` flag. It always prints every group, held-out ones
  included, and always writes Table B in `report.md`. 7.5 allows this: "rehearsals and the
  gate run print every group".
- **Never pass `--held-out`** to anything as part of this rehearsal. That flag belongs to
  `eval.scenarios` and `acceptance_table.py`. There, Table B is printed only after a step
  is accepted on Table A (7.5).
- A held-out row (tipped, seasonal) in this rehearsal can prompt only a general fix,
  accepted on Table A like any other. It decides nothing, and it is not tuned against.

## 8. Compliance and legal
Synthetic data only. No real people, companies, banks or money. Every output carries the
rehearsal mark and the limitation line. See [cross-compliance.md](cross-compliance.md).

## 9. Security and fraud
The threat is a bent gate number (stage A plan, section 9). Controls in this run:
- Seed 11 is a development seed, never a gate seed. The gate refuses it without
  `--rehearsal`.
- Nothing is overwritten: a new, empty `--out`.
- Never commit `data/`, CSVs or the output folder. The gate refuses an `--out` inside the
  repo, and `.gitignore` covers `/data/` and `*.csv`. Check `git status` is still clean after the run.

## 10. Build steps
| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | Checks in 5.1 | me | S | — |
| 2 | The command in 5.2, with memory sampling | me | S | 1 |
| 3 | Fill in 7.1; open a docs-only pull request with the numbers | me | S | 2 |
| 4 | The 9b call by 7.2; tell the founder at the checkpoint after rehearsal 1 | me | S | 3 |
| 5 | If 9b is built: one pull request, accepted on Table A | agent | M | 4, founder's yes |

### 10.1 What happens on each outcome
The outcome line is what the gate would say if this were the gate run. It decides nothing.

| Outcome line | What we do before rehearsal 2 |
|---|---|
| CONTINUE | Nothing to fix. Make the 9b call by T4a. |
| ONE RETRY | Find the failing test and group. A general fix goes to its own pull request, accepted on Table A, with the founder's yes. A held-out row alone prompts only a general fix. A T4a fail is the 9b case |
| HOLD (a T5 fail, or a test not run) | A defect in the path. Find it in `t5.md` or "Errors", fix it in its own pull request with the founder's yes, as `ml-gate.md` did for its two one-in-6,585 defects |
| KILL (T1 fails on all forecasts or control) | Not expected: all forecasts read 84%+ at gate size. Stop and bring the table to the founder the same day |

### 10.2 What feeds rehearsal 2 and the pack
- **Rehearsal 2** (Fri 2026-12-18, seed 12, at 12,000 accounts) runs the same command with
  `--seed 12` and a new folder, `~/shortfall-gate/rehearsal-2-seed-12`. It runs on any fix
  merged after rehearsal 1, and on 9b if built. Carry over from here: the commit, run time,
  peak memory and jobs, to compare.
- **The pack the founder reads on 2026-12-18** (75 minutes) comes from this run's panel:
  `pilot/<dataset id>/pack/reading_pack.md`. 28 participants, the first 4 of each income
  type by id. It is built on 2026-12-17 (calendar).
- Checkpoint 3 on 2026-12-18 is go or no-go for the freeze, and 9b in or out.

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Laptop time | about 10 minutes, plus checks | — | `ml-gate.md` (521 seconds) |
| Disk | under 10 GB, until 2026-12-22 | — | estimate |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| T4a reads near 0.77, inside its interval (±0.010 at gate size) | The 9b call turns on noise | Decision 14 reads the point value. Record the interval too | 2026-12-16 |
| Memory runs out at 8 jobs | The run stops; the test reads "not run" | 5.1 step 4; fall back to `--jobs 4` | 2026-12-16 |
| The output folder size is not known | Disk fills mid-run | 5.1 step 5; record `du -sh` | 2026-12-16 |
| Whether the freeze's 9b exception waives the founder's yes | — | Settled 2026-12-10: 9b needs the yes | Settled |
| When the ML-A4 one-scenario runs happen | — | Settled 2026-12-10: after the review; 7.5 now says so | Settled |
| The report takes over 30 minutes | Section 10 says both roads would drop to 500 paths, a code change under the freeze | Run time in 7.1 | 2026-12-16 |

## 13. Decisions needed from you
- [x] Step 9b needs your yes to merge, even though section 2 names it the freeze's one
      exception. **Decided 2026-12-10.**
- [x] The ML-A4 one-scenario runs wait until after the review. **Decided 2026-12-10.**
