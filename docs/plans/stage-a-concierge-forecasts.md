# Plan: Stage A — synthetic pilot of weekly shortfall forecasts

Date: 2026-12-08 · Status: draft, round 2 (ML half done, tag `stage-a-v0.1`; pilot not started)

Stage A shows, on synthetic people only, that a weekly forecast can warn of a cash shortfall a
week ahead. It worked if, on 12,000 fresh synthetic accounts, the frozen forecast catches at
least 60% of shortfalls 7 days ahead with at most 1 false alarm per user per month in each of
15 groups, and every weekly forecast for 490 synthetic participants arrives through the
importer and `run.py` without a fault.

**The review is on 2026-12-22, 14 days from today. That is tight:** 15 pull requests in 11
days, one reviewer, one spare day. Section 10 plans it day by day and says what is cut first.

- **All users are synthetic, for good**
  ([decision 0003](../decisions/0003-synthetic-users-only.md)). This plan has no real
  participants, no real bank exports (yours included), no payments and no consent step.
- **The file name comes from the first plan,** a concierge pilot with real people. Decision
  0003 replaced that pilot with the synthetic one below. This file replaces
  [stage-a-forecast.md](stage-a-forecast.md), which covered only the ML half.
- **Ids.** `ML-`, `CO-` and `FR-` ids are parts of [cross-ml-platform.md](cross-ml-platform.md),
  [cross-compliance.md](cross-compliance.md) and
  [cross-fraud-and-risk.md](cross-fraud-and-risk.md). C1, C2 and M3 are requirements in
  [requirements-risk-ml.md](requirements-risk-ml.md). "Stage B row 3" is a row of the gate
  table in [stage-b-forecast-app.md](stage-b-forecast-app.md), section 2.
- **Owners.** *You* is the founder. *Me* is the assistant leading the build. *Agent* is a
  coding sub-agent.
- **Numbers.** "Proposed" marks a number for you to confirm. "Estimate" marks a guess. Every
  measured number is on synthetic data, from the code on `main` at `db47bf4` on 2026-12-08,
  unless it names an older commit.
  - "Development seeds": measured for this plan on seeds 1207 and 11–17, each with 500
    accounts of `ml/configs/synth_hard.yaml`. That is 4,000 accounts, 54,752 forecasts and
    3,970 shortfalls, at 500 paths, with the alert at 0.10 and the reference population
    that decision 4 proposes.
  - "Review run": measured by the reviewer of this plan's first draft. Used for T5, for
    speed and for a few cross-checks, and marked where used.
  - Neither set of scripts is in the repo. Step 1a commits one: `ml/scripts/acceptance_table.py`
    reproduces Table A (7.3) exactly from `db47bf4`'s forecasts. On generator 1.2.0 one
    Table A cell moves in the third digit: `pay_delay` coverage, 0.673 to 0.674
    (`ml-gate-report.md`). From step 1a on, Table A is what that script prints on `main`.

## 1. Goal
Show that the Stage A forecast warns of shortfalls on synthetic people it was not tuned on,
when it runs week by week through the path a participant would use: an export file laid out
like a bank download, the importer, `run.py`, a saved message.

**Metric:** share of shortfalls caught 7 days ahead on the gate set, with at most 1 false
alarm per user per month: **at least 60% in each of 15 groups** (test T1, section 2). On
development seeds: 84.6% over all forecasts (3,358 of 3,970) at 0.38 false alarms. The lowest
of the 15 groups is seasonal income, at 62.8%.

## 2. Gate in / gate out
- **Gate in:** none. Stage A is the first stage ([README.md](README.md)). What the pilot
  needs is on `main` (`db47bf4`; 117 unit tests pass):
  - Tag `stage-a-v0.1` (`282e5c8`): generator, cleaning, recurring detection, income
    profile, three forecasts, backtest, weekly message.
  - PR #1: the importer and `run.py`. PR #3: the harder scenarios, two held-out income
    types and the per-scenario report.
  - PR #4: fix 1, the wider range. It is in the tag whatever else is cut (decision 4).
  - PR #5 (`ml-forecast-followup.md`): forecasts dated before an account opens are dropped;
    past weeks are drawn only from open days; `run_backtest(reference=…)`; `income_profile`
    no longer crashes on empty income; `merge_into` matches rows on amount and description
    within 3 days; `run.py` caches its reference population per date; one shared alert
    threshold, 0.10, which you chose.

  Steps 1a, 1b, 2 and 5 start on 2026-12-09 and need no decision. Every decision in section
  13 has a default, so no step waits on one.

- **Kill / continue:** one review on **2026-12-22**, on numbers from one gate run on
  2026-12-21. CONTINUE needs three things:
  1. All five tests in the table below pass.
  2. Step 12 is merged: no file in the repo still describes real participants (CO-A3).
  3. The model-risk row for Stage A is met (section 8): the model index is the inventory,
     every result carries its limitation line, and the gate numbers come from this protocol.

**How the test is run.** Fixed now, so the result cannot be bent later.

1. **Frozen code.** Tag `stage-a-v0.2` on 2026-12-19. Three things freeze with it: the alert
   rule, the reference population and the number of paths. Nothing under `ml/` merges
   between the tag and the review. The rule stays one constant, `DEFAULT_THRESHOLD = 0.10`
   in `risk/shortfall.py`, as `ml-forecast-followup.md` has it. This plan no longer adds
   `ml/configs/alert.yaml`; where another plan names that file, it means this constant.
   **Early freeze, from 2026-12-10 (after PR #32):** nothing under `ml/src` or `ml/configs`
   merges without the founder's yes, so rehearsals 1 and 2 run the code the tag will hold.
   One exception, already in this plan: step 9b may be built, if rehearsal 1 reads
   freelance coverage under 0.77. **Decided 2026-12-10:** it still needs the founder's yes
   to merge, like everything else under the freeze (draft PR #40, `ml-freelance-coverage.md`). Dependabot PRs touching ML dependencies or the Python base image wait until
   after the review. **Decided 2026-12-10:** all three open Dependabot PRs (#34 typescript,
   #35 setup-python, #36 checkout) stay open, unmerged, until after the review on
   2026-12-22. Docs-only PRs still merge under the usual bar. The tag on 2026-12-19
   still needs the founder's yes.
2. **Gate set.** `ml/configs/synth_gate.yaml`: the hard config at 12,000 accounts and 180
   days (2026-06-01 to 2026-11-27), about 71,000 user-months. Forecasts are made on 16
   Thursdays, 2026-07-30 to 2026-11-12. You pick the seed on 2026-12-21, after the tag
   (ML-A2, ML-S15). It may not be 42, 4242, 1207 or 11–17; the gate command refuses them.
3. **Tuning stays on development seeds,** on the acceptance set: their accounts with one of
   the five default income types. Tipped and seasonal accounts never fit, accept or reject
   anything (ML-S15, level 3). Their rows are printed only after a step is accepted (7.5).
4. **One reference population** feeds every pooled statistic and the range calibration, on
   both roads: 300 accounts of the standard config on seed 4242, over the set's own 180
   days, read only up to each forecast date (decision 4). Never the gate set. ML-S15's rule
   5 allows two sources; this is the stricter one.
5. **One run.** The gate set is generated and scored once. A second run happens only under
   ONE RETRY, on a new seed.
6. **Counts with rates.** Every rate is printed with its count, its 95% interval and the
   dataset id (ML-A1, ML-A3). Intervals are resampled by account (cross-ml-platform.md,
   "Intervals"). A gated rate needs at least 400 shortfalls behind it (ML-S18). On seed 11
   at 12,000 accounts the smallest gated group held 656 (7.3). A group that ends under 400
   counts as not passed.
7. **Scoring.** As in `eval/metrics.py`. A shortfall is an account at or above $0 on the
   forecast date that goes below $0 within 7 days. Accounts already below $0 are left out.
   A false alarm is a warning with no shortfall in those 7 days. Per user per month = false
   alarms ÷ user-weeks × 30.4 ÷ 7. A forecast dated before an account's first transaction is
   not counted (built, PR #5).
8. **Two roads, one answer.** All 12,000 accounts are scored in batch by
   `shortfall_ml.eval.scenarios` (T1–T4). 490 of them, the pilot panel, also go through files
   week by week (section 4). T5d checks that both roads give the same answer.
9. **A set that can fail.** On the gate set the naive forecast, repeat last week, must stay
   under 60% caught (25.8% on development seeds). If it passes, the set is too easy and the
   result is ONE RETRY on a harder config.
10. **In a gate run, a test that was not run counts as failed.** If no gate run happens by
    2026-12-21, the result is HOLD. **Decided 2026-12-10:** a crash, or a test that did not
    run, gives HOLD, not KILL, because there is then no complete gate run (`ml-gate.md`,
    "The outcome"). Tipped and seasonal are gated in T1 and T2 on the gate run like any
    other group; 7.5's "decides nothing" applies to Table B during development
    (`ml-gate.md`, "How 7.5 reads here"). If the gate run crashes with no table and no
    code at fault, you pick a new fresh seed and the gate runs once more that day, if time
    allows; both seeds and the crash are recorded (`ml-gate-run.md`, 10.3).

**The 15 groups** for T1 and T2: all forecasts; the control group (no scenario, a default
income type); each of the 7 income types (gig, hourly, freelance, two jobs, salaried, and
the two held out: tipped and seasonal); each of 6 scenarios (`income_drop`, `job_loss`,
`pay_delay`, `rent_increase`, `new_bill`, `bnpl`). Groups overlap: an account with two
scenarios counts in both.

**Three known failures are reported but not gated** (decision 2):

- `cold_start`: accounts with little history. 41.3% caught today. Stage B's work (its row
  3; requirements C1, C2).
- `shock_cluster`: clusters of unexpected expenses. 41.5% caught today. Stage B row 2. The
  scenario plan calls them partly a hard limit (`ml-hard-scenarios.md`).
- The stated chance, which is up to 17 points too high (7.4, finding 6). Stage B row 4. The
  review record prints the reliability table.

| # | Test | CONTINUE needs | Status on `main`, development seeds (numbers in 7.3) |
|---|---|---|---|
| T1 | Alerts meet the memo's bar | In each of the 15 groups: at least 60% of shortfalls caught 7 days ahead, and at most 1.0 false alarm per user per month, at the frozen rule | Passes: 15 of 15 |
| T2 | The simulation beats both baselines | In each of the 15 groups: (a) ETS catches fewer when its threshold is moved to the simulation's false-alarm rate; (b) the simulation's mean error over 14 days is below ETS's and below repeat-last-week's | Fails in 1 of 15: mean error after a job loss |
| T3 | The range is honest on ordinary accounts | P10–P90 coverage between 0.75 and 0.85 in the control group | Passes |
| T4 | Freelance income | (a) P10–P90 coverage between 0.75 and 0.85 on freelance control accounts. (b) Freelance mean error on the standard set (seed 42) no higher than the tag's $814 | (a) passes with no margin. (b) passes |
| T5a | Round trip | Each panel participant's full history, written in all 7 layouts and read back, equals the generator's: dates, signed amounts and daily balances to the cent. 3,430 of 3,430 files | Cannot run: the repo has no export writer |
| T5b | Weekly refresh | After every weekly import, the stored balance on the forecast date equals the generator's to the cent, in every participant-week (about 6,700) | Passes in a review run. No committed check |
| T5c | No crashes | `run.py` returns a forecast and a message in every participant-week | Passes in a review run. No committed check |
| T5d | Same answer by either road | For the same account and date, the saved record and the batch report give the same warn decision and the same 7-day and 14-day chance, and P10, P50 and P90 within 1 cent, in every forecast of the panel. The message is the same whichever layout the history came through | Fails: the roads draw different paths from different pools |
| T5e | The message is true to its numbers | 0 figures in any saved message differ from its record. "Heads up" appears exactly when the frozen rule fires. No message says "on track" with under 60 days of history. Every saved file names its dataset | Fails: no record is saved; "Heads up" also fires on the 14-day chance; "on track" on short history |

**Why these lines.**

- T1 is the memo's bar: "catch at least 60% of shortfalls, with no more than 1 false alarm
  per user per month". It passes on development seeds today, as it did at the tag on seed
  42 (93% at 0.38). What is new is where it is checked: accounts the code never saw, 15
  groups, a rule frozen first.
- Three tests fail today: T2 in one group, T5d and T5e. T5a cannot run until step 2. T4a
  passes by 0.014, less than its own interval (±0.017), so step 9b asks for 0.77.
- 0.75–0.85 is the 0.80 target ± 0.05. It has two sides so that a range too wide to be
  useful fails too. Stage B tightens it to 0.80–0.86 (its row 5).
- T5d asks for the same answer, not a close one. Two random seeds alone disagree on 1.3% of
  warn decisions at 500 paths and 0.9% at 1,000 (review run; 1.4% and 0.8% on two
  development seeds for this plan). A 99% line would sit inside that noise. Steps 5 and 9a
  make both roads draw the same paths from the same pool, so equality can be asked.
- 60 days is the backtest's own minimum history (`min_history_days = 60`), and the line
  under which `run.py` already prints a warning to the operator.
- On today's numbers KILL is far away: all forecasts would have to fall from 84.6% to under
  60%. The likely results are CONTINUE or ONE RETRY.

| Result on 2026-12-22 | What we do |
|---|---|
| T1–T5 all pass | **CONTINUE**, once step 12 and the model-risk row are in; if one is missing, the day it lands. Stage B's gate in is met (its section 2, line 1). Its day 0 is the day you declare CONTINUE. Step 13 records the gate table. |
| T1 fails on all forecasts or on the control group | **KILL.** The memo's rule: change direction. Stage B does not start. A decision record says which number failed and on which dataset. Next comes a new memo that re-tests the wedge (credit building or scam protection) or the segment, on synthetic data. The generator, importer and gate harness are kept. |
| T1 fails in another group; or T2, T3 or T4 fails; or the set is too easy (item 9) | **ONE RETRY.** Fixes until 2026-12-31. Tag `stage-a-v0.3` on 2027-01-02. One gate run on 2027-01-04, on a new seed you pick that day. Review on 2027-01-05 (decision 1, decided 2026-12-10). If T1 fails again: KILL. If only T2, T3 or T4 fails again, it comes to you with the numbers: carry it into Stage B as a named known failure (its rows 5 and 6 test the range and the income types again), or KILL. |
| Only T5 fails, or no gate run happened | **HOLD.** A defect in the path, not a verdict on the forecast. Stage B stays closed. The defect is fixed and T5 runs again on the same seed. If the fix touches forecast code, the whole gate runs again on a new seed. Still open on 2027-01-05: it comes to you, for more time or KILL. |

## 3. Scope
- **In:**
  - The synthetic pilot: 490 participants, a forecast on each of 16 weekly dates, through
    export files, the importer and `run.py`.
  - Export writers for the 7 layouts the importer reads (ML-S2), named `L1`–`L7`.
  - The gate report: `shortfall_ml.eval.scenarios` with seeds, the frozen rule, counts and
    intervals, both baselines, income types, the reliability table and a dataset id
    (ML-A1, ML-A2, ML-A3, ML-A5); and a committed script that makes Table A.
  - The report and the message brought under the one alert rule, which is built.
  - One reference population, one calibration and the same draws on both roads.
  - The defects the gate still needs fixed: a late opener forecast differently in a batch
    than alone, one layout that changes the message, "on track" on short history, a pay
    stream that has stopped, the margin on the freelance range.
  - You as user zero: a reading pack of 28 participants.
  - The stale-wording sweep (CO-A3) and the review record.
- **Out (explicitly):**

| Out of Stage A | Picked up by |
|---|---|
| Real participants, real bank exports (yours included), recruiting, payments, consent | Nobody: there are none (decision 0003) |
| Catching shortfalls on accounts with little history (pooled priors; fix 2 in `ml-hard-scenarios.md`) | Stage B row 3; requirements C1, C2. Stage A only stops the message saying "on track" |
| Catching clusters of unexpected expenses (a low-cushion warning; fix 3 in `ml-hard-scenarios.md`) | Stage B row 2, where the pass mark follows what an oracle can catch, and its cushion line (its 7.7). Unless decision 2 gates it here |
| Making the stated chance match what happens | Stage B row 4. Stage A prints the reliability table (ML-A5) |
| An honest range on scenario accounts | Stage B row 5. Stage A gates the control group only |
| Trained models, a feature store, a registry, weekly retraining | Stage B |
| LLM wording | Stage B row 7. `llm_normalize` stays a stub |
| A simulated reaction to a warning | Stage B (its 7.9). Stage A participants do not react |
| An app, a database, a synthetic aggregator, notifications | Stage B |
| The demo on Railway | [demo-on-railway.md](demo-on-railway.md). It uses the same forecast code, so its CI job must pass on every Stage A pull request |
| Real company names in generated descriptions, beyond the two lender names step 1b replaces; the bank names in the importer's own notes and tests | Decisions 1 and 2 in cross-compliance.md (CO-A6). Everything Stage A adds says `L1`–`L7` |
| Renaming `--participant` and `data/participants` | When Stage B reuses the code (CO-A3) |
| A sealed scenario pack; a second generator | cross-ml-platform.md, hold-out levels 6 and 7 |
| Advances and underwriting; accounts and cards | Stages C and D |
| Anything built ahead of its gate | Nothing. Steps 5, 8, 9a and 9b fix defects in the Stage A forecast. They are not Stage B's models |

- **Limitations:**
  - Willingness to pay cannot be tested; there are no real users.
  - Whether a warning changes what a person does cannot be tested. Synthetic participants
    do not read.
  - Every number is a number about the generator. Each report carries the fixed sentence
    from ML-S17: "Measured on synthetic data (dataset `<id>`). It shows the model handles our
    generator. It says nothing about real people."
  - The importer is tested only on files our own writer made. A layout detail that the
    writer and the importer both get wrong stays unseen. No real export is ever used
    (CO-A4).

## 4. Product
There is no customer. A synthetic participant "receives" a message as a saved file. The memo
made you user zero through your own transaction history. Decision 0003 and CO-A4 rule that
out, so you are user zero as the first reader.

| Who | What they do | How many |
|---|---|---|
| Synthetic participants | Accounts drawn from the gate set; for rehearsals, drawn the same way from a development seed. Each keeps its generated account id, such as `acct_0457` (never a name), so both roads know it by one id. Each has one income type and one export layout | 490: 70 per income type, 70 per layout |
| You | Read the pack. Pick the gate seed. Run the review | 1 |

**One simulated week, for one participant.** It repeats on each of the 16 forecast dates. A
participant whose account opens late joins on the first forecast date after it opens.

1. **Export.** The writer saves the participant's transactions as a CSV file in that
   participant's layout. The first file holds all history up to the day after the forecast
   date. Each later file holds the days since the last one, plus at least 7 days of overlap.
   Every second file is cut partway through its last day, as a download taken at noon would
   be. The forecast never reads that day.
2. **Import.** `python -m shortfall_ml.data.importers EXPORT.csv --participant acct_0457`,
   with `--current-balance` for layouts that carry no balance column. The importer merges
   the file into the participant's history.
3. **Forecast.** `python -m shortfall_ml.run --participant acct_0457 --as-of 2026-07-30 --save`.
4. **Saved.** Two files: the message as text, and a record of every number behind it.
5. **Scored later.** Once 7 and 14 simulated days have passed, the scorer compares the
   record with what the generator says happened.

**The message.** Plain text from a fixed template (`messages/weekly.py`). Two examples from
`run.py` on `main`, on generated accounts of development seed 1207.

A warning, with 88 days of history:

```
Your money forecast for Fri Aug 28 to Thu Sep 10:

- Likely lowest balance: -$731; in a bad case: -$946 around Sun Sep 6.
- Chance of going below $0 in the next 7 days: 89%.
- Bills coming up: Rent Payment Oak Hill Apts $550 (Fri Sep 4).
- Next expected pay: about $839 from Acme Staffing Payroll on Mon Sep 7.

Heads up: you may be about $731 short (up to $946 in a bad case) around Sat Aug 29. Moving a bill or holding back spending until Mon Sep 7 would help.
```

No warning, with 6 days of history. No bill and no pay is known yet, and the message still
says "on track":

```
Your money forecast for Fri Oct 16 to Thu Oct 29:

- Likely lowest balance: $2,621; in a bad case: $2,541 around Sat Oct 24.
- Chance of going below $0 in the next 7 days: 0%.
- No regular paycheck detected; your income here is irregular.

You look on track for the next two weeks.
```

**What changes in the message during Stage A** (proposed; decisions 3 and 6):

| Today | After | Why (development seeds) |
|---|---|---|
| "Heads up" fires on the 7-day chance or the 14-day chance. The report counts only the first. One message from `run.py` says "Chance of going below $0 in the next 7 days: 5%" and closes "Heads up: money looks tight next week" | "Heads up" on the 7-day chance only. The 14-day chance is shown as a plain line. The closing line speaks about this week | 21% of all "Heads up" messages fire on the 14-day chance only; among accounts at or above $0, 41%. Counted by their own words, false alarms are 0.76 per user per month, not 0.38. Hourly accounts reach 1.17 |
| "You look on track for the next two weeks" at any history length | Under 60 days of history the message says how much history it has and never says "on track" | On accounts that opened late, 86 of 189 shortfalls came right after an "on track" message |
| Nothing says the data is generated | The first line names the dataset | CO-A1, CO-A2 |

Proposed wording under 60 days of history, when the rule does not fire:

```
Your money forecast for Fri Oct 16 to Thu Oct 29:

- I have 6 days of your history. I need about 60 to learn your bills and pay.
- Balance today: $2,628.
- No regular paycheck detected; your income here is irregular.

I can't yet say whether the next two weeks are safe.
```

When the rule fires under 60 days, the first line above is added to the normal warning.
Stage B replaces the 60-day line with the three cold-start stages of requirement C1.

**The pack you read.** 28 participants: the first 4 of each income type, by id, so nobody
picks favourites. They come from rehearsal 1's panel (seed 11), because the gate set does
not exist until 2026-12-21. For each one: the generated statement (the read that ML-S16 asks
for: 4 per income type) and three saved messages: the first, the last, and the first warning
if there is one. That is 28 statements and up to 84 messages, about 75 minutes (estimate:
30 for the statements, as cross-ml-platform.md has it, and 45 for the messages).

You mark what a real statement would not show, and any line that is wrong, unclear or
unkind. A line that is wrong is fixed before the tag, which then moves to the spare day,
2026-12-20. Every other mark becomes a generator issue or a wording issue. The read is not
one of T1–T5. ML-S16 proposes its own pass mark for the statements: at most 1 mark in 10.

## 5. Architecture
No service and no new top-level folder. Everything sits in decision 0001's Stage A folders
(`ml/`, `docs/`, `scripts/`, `.github/`) plus the local `data/` folder, which is never
committed ([0001](../decisions/0001-repository-layout.md)).

| Path | State | What it does |
|---|---|---|
| `ml/src/shortfall_ml/data/synth.py`, `data/scenarios.py` | Exists; step 1b | Generator: 7 income types, 8 scenarios, truth tables. Step 1b adds a version string and the manifest, and replaces two lender names |
| `ml/src/shortfall_ml/data/exporters.py` | New, step 2; step 4 | Generated history to an export file, in each of 7 layouts, with the manifest beside it |
| `ml/src/shortfall_ml/data/importers.py` | Exists; step 4 | Export file to the project schema; merges weekly refreshes; carries the dataset id |
| `ml/src/shortfall_ml/clean/merchants.py` | Exists; step 6 | Cleanup rules. Step 6 adds the descriptions one layout rebuilds |
| `ml/src/shortfall_ml/run.py` | Exists; steps 4, 5, 9a | One participant and one date to a forecast, a message and saved files |
| `ml/src/shortfall_ml/recurring/detect.py` | Exists; step 8 | Bills and pay that repeat; their schedule |
| `ml/src/shortfall_ml/forecast/simulate.py` | Exists; steps 5, 9a, 9b | The simulation forecast |
| `ml/src/shortfall_ml/forecast/reference.py`, `ml/configs/synth_reference.yaml` | New, step 9a | The one reference population and its statistics for each forecast date, cached |
| `ml/src/shortfall_ml/risk/shortfall.py`, `messages/weekly.py` | Exist; steps 3, 7 | The alert rule (one constant) and the template message |
| `ml/src/shortfall_ml/eval/scenarios.py`, `ml/scripts/acceptance_table.py` | Exists; new. Steps 1a, 3, 9a | The gate report (T1–T4); the script that makes Table A |
| `ml/src/shortfall_ml/eval/pilot.py` | New, step 10 | The replay, scoring from saved records, checks T5a–T5e, the reading pack |
| `ml/src/shortfall_ml/eval/gate.py`, `ml/configs/synth_gate.yaml` | New, step 11 | One command that runs the report and the replay and prints the gate table; the gate set |
| `docs/decisions/<next number>-stage-a-review.md` | New, step 13 | The review record |
| `data/pilot/<dataset id>/` | Local only | `exports/`, `participants/`, `truth/`, `pack/`, `manifest.json` |

```
generator (config + seed) ------------> truth: later balances, scenario labels, income types
     |  transactions, accounts           (kept under truth/, never in a participant folder)
     v
export writer -- one CSV per participant per week, in that participant's layout
     v
importer ------- participants/<id>/transactions.csv, accounts.csv
     v
run.py --as-of <Thursday> --save -- forecasts/<date>.txt (message), <date>.json (numbers)
     v
pilot scorer --- compares saved numbers with truth once 7 and 14 days have passed --> T5 --+
                                                                                           v
batch report on all 12,000 accounts, same forecast code and rule ------> T1-T4 ---> gate table
```

`run.py` and the batch report read the same reference population (step 9a).

**Vendors.**

| Vendor | Used for | Why | Fallback |
|---|---|---|---|
| GitHub (repository and Actions) | Review and CI | Already in use (`.github/`) | Every step and the gate run work offline on a laptop: `pytest ml/tests` and the gate command need no network |
| None other | — | Stage A uses no aggregator, LLM, payment, identity or hosting vendor | — |

Libraries are the ones already in `ml/pyproject.toml`: Python 3.12, numpy, pandas,
statsmodels (for ETS), matplotlib and pyyaml. No new dependency is planned.

## 6. Data
**Sources.** The generator only. No dataset about people is brought in (CO-A5).

| Data | Config | Seed | Size | Used for |
|---|---|---|---|---|
| Standard set | `ml/configs/synth.yaml` | 42 | 500 accounts × 180 days, 5 income types | The tag's results; T4b; the regression check in CI |
| Development sets | `ml/configs/synth_hard.yaml` | 1207, 11–17 | 8 × 500 accounts; 7 income types; each of 8 scenarios on about 1 account in 5 | All tuning (on Table A's accounts) and every "today" number. At 12,000 accounts: the first replay, both rehearsals and the reading pack |
| Gate set | `ml/configs/synth_gate.yaml` | Yours, picked 2026-12-21 | 12,000 accounts × 180 days | T1–T4. Seen once |
| Pilot panel | 490 accounts of the gate set | Same | 70 per income type, 70 per layout | T5 |
| Reference population | `ml/configs/synth_reference.yaml`: the standard config's settings | 4242 (proposed, decision 4) | 300 accounts × the same 180 days; 5 income types | Pooled statistics and the range calibration, on both roads. Never scored. Never a gate seed |

**Schema.** No change to the transaction schema (`data/schema.py`): `account_id`, `date`,
`amount` (signed dollars), `description`; and per account `account_id`, `opening_balance`.

New in Stage A:

- **Forecast record,** `forecasts/<date>.json` (step 4): participant id, forecast date, days
  of history, balance, the 14 daily P10, P50 and P90 values, the 7-day and 14-day chance, the
  rule, whether it warned, the bills and pay quoted, the number of paths, the commit, and
  the dataset ids of the participant's set and of the reference population.
- **Manifest,** `manifest.json` beside each generated set (ML-S13): generator version,
  commit, config hash, seed, row counts. The dataset id is
  `gen<version>-<first 8 characters of the config hash>-s<seed>`.
- **The id travels with the data** (step 4). The export writer copies the manifest beside
  its files. The importer copies the id into the participant folder. `run.py` prints it
  and saves it. Proposed (decision 12): the importer and `run.py` stop when it is missing,
  so a file the generator did not write cannot be imported or forecast.
- **Layout ids.** `L1`–`L6` are the six layouts in the order the importer's docstring lists
  them, each defined in `data/exporters.py` by its column list alone. `L7` is the
  docstring's "anything else": Date, Description, Withdrawals, Deposits. `L6` is the
  payment-app layout of step 6. No file, test or record that Stage A adds carries a bank's
  name.

**Labels.** All come from the generator. Nobody labels anything by hand.

| Label | How it is made | Used by |
|---|---|---|
| Shortfall within 7 and 14 days | From the generated balances after the forecast date | T1, T2, T5d, the reliability table |
| Balance on each of the next 14 days | The same | Mean error, P10–P90 coverage (T2–T4) |
| Scenario, start and end | `labels_scenarios` | The scenario groups |
| Income type | `accounts.persona` | The income-type groups |
| True recurring streams | `labels_recurring`, `labels_transactions` | Detection precision and recall (7.1) |

Truth stays apart (ML-S14). `run.py` reads only a participant folder, and no truth table is
ever written there. A forecast is scored only when its 7 or 14 days lie inside the generated
history (requirement M3). The last forecast date, 2026-11-12, leaves 15 days.

Your marks on the reading pack are notes, not labels. Nothing is trained on them.

**Retention and deletion.** Every file can be made again from its dataset id, so nothing
needs keeping. Pilot files live under `data/pilot/`, which git ignores, and are deleted once
step 13 merges. The review record keeps only tables of totals and the dataset ids. No CSV
file and no saved forecast is ever committed.

## 7. AI/ML

### 7.1 Models

| Model | Purpose | Inputs | Method | Baseline it must beat | Metrics and targets | How it fails safely |
|---|---|---|---|---|---|---|
| Merchant cleanup (`clean/merchants.py`) | Group payments to the same payee | `description` | Rules. `llm_normalize` is a stub and is never called | The raw description | The message is the same whichever layout the history came through (T5d). On the standard set, 156,812 distinct descriptions map to 69 merchants | An unknown description stays as its own payee. Nothing is dropped; the amount still counts |
| Recurring detection (`recurring/detect.py`) | Find bills and pay that repeat | Cleaned transactions up to the forecast date | Rules: weekly (7 ± 1 days, 3 or more times), every two weeks (14 ± 2, 3 or more), monthly (30 ± 4, 2 or more); regular gaps; steady amounts; bank fees excluded | No detection: all flows treated as irregular, as ETS does | Against the generator's streams: precision, recall and cadence accuracy each at least 0.95, the unit test's floor. Measured: 0.99 to 1.00 on the standard set and on two development seeds | A stream it misses stays in the history, so its amounts are still drawn with the irregular flows. A stream that has stopped is the known gap (step 8) |
| Income profile (`income/model.py`) | Describe income in the `run.py` printout | Income in the last 8 weeks; detected streams | Sums and percentiles on weekly and two-week totals | None. It describes; it feeds neither the forecast nor the alert | Not scored. It must never stop a forecast: T5c | With no income in the window it returns a row of zeros (PR #5) |
| Balance forecast: the simulation (`forecast/simulate.py`) | The balance on each of the next 14 days as a range (P10, P50, P90), and the chance of going below $0 within 7 and 14 days | Transactions up to the forecast date; detected streams; daily balances; the reference population | Detected bills and pay go on their expected dates, with each stream's own amount noise. Everything else is drawn as whole past weeks, weekday-aligned, from the last 56 days. Fix 1 adds three things from the pool: large one-off expenses at the pooled rate, an income drop in the pooled share of paths, and one stretch factor per day that would have given 80% coverage on the pool's own past forecasts. 500 paths in the backtest and 1,000 in `run.py` today; one number after step 9a | Repeat last week. ETS: additive, weekly season, fitted on the last 56 days | T2 in 15 groups. T3: coverage 0.75–0.85 in the control group. T4 for freelance | The message quotes the bad case (P10) beside the likely case. Under 60 days of history it says the forecast is weak (step 7). If no forecast can be made, no message is written |
| Alert rule (`risk/shortfall.py`) | Decide when to warn | The simulated chance of going below $0 within 7 days | One threshold, 0.10, in one constant that `run.py`, the demo and the reports read (decision 3) | ETS's chance at the same false-alarm rate; repeat-last-week's yes or no | T1 in 15 groups | A wrong warning costs attention, not money: nothing moves in Stage A. A missed shortfall is the costly error, so the threshold sits low: about half of warnings are false (precision 0.48) |
| Weekly message (`messages/weekly.py`) | Say the forecast in plain words | Computed numbers only | A fixed template. No LLM | None. It is the baseline that Stage B's LLM text must match | T5e: 0 figures that differ from the record | Every figure is formatted straight from the forecast. No forecast, no message |

### 7.2 Results on the standard set (synthetic data, seed 42)

| Model | Mean absolute error | Caught 7 days ahead | False alarms / user / month | P10–P90 coverage |
|---|---|---|---|---|
| Simulation at the tag, threshold 0.05 | $295 | 93% (390 of 418) | 0.38 | 0.71 |
| Simulation on `main`, threshold 0.10, reference pool | $292 | 92% (386 of 418) | 0.37 | 0.82 |
| ETS | $595 | 73% | 0.93 | 0.78 |
| Repeat last week | $1,132 | 22% | 0.41 | 0.00 |

- 500 accounts, 16 forecast dates, 418 shortfalls. At the tag the threshold, 0.05, was
  chosen on the same data it is reported on (ML-A2).
- `ml-forecast-followup.md` reports `main` at 300 paths: 93% at 0.38, coverage 0.82, error
  $292. The row above uses 500 paths. The two agree within the noise of the draws.
- With `run.py`'s pool the row reads 93% (389), 0.33 and 0.80. As the report runs today,
  pooling over the scored accounts: 93% (388), 0.35 and 0.81.
- Mean error by income type on `main`, simulation / ETS / repeat last week: freelance $800 /
  $957 / $1,380; gig $198 / $382 / $600; hourly $212 / $543 / $1,199; salaried $207 / $857 /
  $1,977; two jobs $191 / $463 / $899. Salaried rests on 7 shortfalls.
- `stage-a-forecast.md` lists three open issues. Coverage below 0.80 is now T3. Freelance
  error of $814 is now T4. The importer was not tested on a real export: decision 0003
  rules one out, so T5 tests the importer on generated exports in every layout.

### 7.3 The hard set today (synthetic data, development seeds)

`main` (`db47bf4`), alert at 0.10 on the 7-day chance. The recipe, which step 1a's script
follows:

- Scored sets: `ml/configs/synth_hard.yaml` with its seed set to 1207, 11, 12 … 17 in turn.
- Pool: `ml/configs/synth.yaml` with seed 4242 and 300 accounts, on the scored set's start
  date and days.
- Forecasts: `run_backtest(txns, balances, net, reference=(pool_txns, pool_balances))` with
  its defaults: all three methods, 500 paths, seed 0.
- Groups: `scenario_windows` in `eval/scenarios.py`; income type from `accounts.persona`.
- ETS at the simulation's false-alarm rate: the most ETS catches at any threshold whose
  false-alarm rate is no higher than the simulation's in that row.
- Intervals: 2,000 resamples of accounts, seed 20261208.

**Table A: the acceptance set.** Development-seed accounts with one of the five default
income types: 3,249 accounts, 44,475 forecasts. Steps 5, 8, 9a and 9b are accepted on these
13 rows and on control coverage by income type (T3 and T4a below). Step 1a's script must
reproduce both.

| Group | Accounts | Shortfalls | Caught | 95% interval | False alarms / user / month | P10–P90 coverage | Mean error | ETS: caught at the same false-alarm rate | ETS: mean error |
|---|---|---|---|---|---|---|---|---|---|
| All five types | 3,249 | 3,489 | 86.4% | 85–88% | 0.41 | 0.730 | $398 | 50.2% | $648 |
| Control | 506 | 544 | 94.9% | 93–97% | 0.40 | 0.817 | $315 | 50.9% | $614 |
| Gig | 996 | 1,065 | 86.8% | 85–89% | 0.45 | 0.740 | $289 | 56.1% | $467 |
| Hourly | 1,017 | 1,460 | 86.8% | 85–89% | 0.56 | 0.722 | $340 | 48.2% | $589 |
| Freelance | 458 | 377 | 90.7% | 88–93% | 0.33 | 0.713 | $826 | 63.9% | $983 |
| Two jobs | 295 | 342 | 83.3% | 79–87% | 0.49 | 0.755 | $282 | 38.0% | $510 |
| Salaried | 483 | 245 | 79.2% | 74–84% | 0.15 | 0.725 | $422 | 38.0% | $911 |
| `income_drop` | 556 | 284 | 87.3% | 83–91% | 0.44 | 0.662 | $464 | 51.8% | $567 |
| `job_loss` | 638 | 352 | 79.8% | 76–84% | 0.37 | 0.397 | $681 | 58.8% | $631 |
| `pay_delay` | 642 | 349 | 84.5% | 81–88% | 0.42 | 0.673 | $409 | 55.0% | $626 |
| `rent_increase` | 664 | 460 | 85.2% | 82–89% | 0.36 | 0.700 | $424 | 50.0% | $666 |
| `new_bill` | 666 | 486 | 83.3% | 80–87% | 0.44 | 0.683 | $431 | 55.8% | $669 |
| `bnpl` | 585 | 283 | 85.5% | 81–89% | 0.38 | 0.708 | $417 | 54.4% | $650 |

**Table B: held-out and ungated rows.** All 4,000 accounts. Printed here once, as the
starting point. From step 1a on they are printed only after a step is accepted (7.5).

| Group | Accounts | Shortfalls | Caught | 95% interval | False alarms / user / month | P10–P90 coverage | Mean error | ETS: caught at the same false-alarm rate | ETS: mean error |
|---|---|---|---|---|---|---|---|---|---|
| All forecasts | 4,000 | 3,970 | 84.6% | 83–86% | 0.38 | 0.729 | $392 | 50.1% | $620 |
| Tipped (held out) | 396 | 290 | 77.6% | 72–82% | 0.38 | 0.780 | $348 | 50.0% | $509 |
| Seasonal (held out) | 355 | 191 | 62.8% | 56–70% | 0.10 | 0.660 | $390 | 39.8% | $495 |
| `cold_start` (not gated) | 769 | 189 | 41.3% | 34–48% | 0.32 | 0.349 | $806 | 38.6% | $717 |
| `shock_cluster` (not gated) | 672 | 400 | 41.5% | 37–46% | 0.13 | 0.298 | $1,151 | 25.2% | $1,277 |

Over all 4,000 accounts the six scenario rows read within 4 points of Table A's. Repeat last
week on the same forecasts: 25.8% caught at 0.40 false alarms; mean error $1,071.

**Test by test.**

- **T1.** 15 of 15 groups pass. Lowest: seasonal, 62.8% (120 of 191). Most false alarms:
  hourly, 0.56.
- **T2.** 14 of 15. After a job loss the mean error is $657 against ETS's $612 (on Table
  A's accounts, $681 against $631). Part (a) passes in all 15.
- **T3.** Control coverage 0.817 on 506 accounts (interval 0.810–0.824). By income type: gig
  0.838, two jobs 0.835, salaried 0.827, hourly 0.811, freelance 0.764.
- **T4.** (a) Freelance control coverage 0.764 on 79 accounts (0.747–0.781). (b) Freelance
  mean error on the standard set: $800.
- **T5a.** With throwaway writers on `b851f65`, 420 of 420 files came back exact. The
  reading code has not changed since.
- **T5b.** 0 of 2,713 participant-weeks differ (review run, throwaway writers).
- **T5c.** 0 crashes in 10,736 calls (review run).
- **T5d.** The roads agree on warn or not in 98.5% of forecasts when the batch is given
  `run.py`'s pool, and in 97.2% as the report runs today (review run). In the payment-app
  layout, 10 of 12 messages differed from the other six layouts' (`b851f65`; the cleanup
  rules have not changed since).
- **T5e.** 21% of all "Heads up" messages fire on the 14-day chance only (19% in the review
  run). "On track" came before 86 of 189 shortfalls on accounts that opened late (85 in the
  review run). No record is saved and no file names its dataset.

**One batch at the gate's size,** run for this plan on development seed 11: 12,000 accounts,
simulation only, 500 paths.

- It took 7.4 minutes: 2.2 to generate and prepare 4.4 million transactions, 5.2 for the
  batch, about 19 seconds a forecast date. Peak memory was 11.1 GB, on a 48 GB laptop. The
  review run reads about 15 seconds and 10.7 GB a date, and about double at 1,000 paths.
- T1 holds: all forecasts 84.3% at 0.39. Lowest group: seasonal, 69.7% (66–73%). Most false
  alarms: two jobs, 0.54.
- T3: 0.819 on 1,595 control accounts. T4a: 0.772 on 228 accounts (0.762–0.782).
- Every gated group holds more than 400 shortfalls. The smallest, seasonal, holds 656.
  Salaried control accounts hold 50: "too few to judge".
- Not gated: `cold_start` 45.8% (612 shortfalls), `shock_cluster` 40.2% (1,176).

### 7.4 What the measurements say

1. **Fixed on `main`: forecasts for accounts that do not exist yet.** Before PR #5, 9,248
   of 64,000 rows (14.4%) were dated before a late-opening account's first transaction, and
   7,710 of them scored an error of $0 and a full range hit. They flattered every row but
   control and cold start: coverage by 0.025 to 0.10, error by $32 to $186, false alarms by
   0.02 to 0.07. The recorded table in `ml-hard-scenarios.md` still includes them.
2. **The report does not score the rule in use.** `run.py` and the demo warn at the shared
   0.10. `eval/scenarios.py` still picks a threshold on the control group of the run it
   reports, 0.05 today, and pools over the accounts it scores (steps 3 and 9a).
3. **The message warns more often than the report counts.** It also warns on the 14-day
   chance. Counting every warning by its own words gives 0.76 false alarms per user per
   month, not 0.38. Hourly accounts reach 1.17, over the cap (step 3).
4. **Two groups fail at the rule in use:** cold start and clusters of unexpected expenses
   (Table B). A lower threshold would lift them, to 62% and 53% at 0.05, but it puts hourly
   accounts over the cap (finding 8). `ml-forecast-followup.md` reads 53% and 63% there, on
   seed 1207 alone, where cold start rests on 15 shortfalls. Cold start follows history: 31%
   caught with 1–7 days, 31% with 8–14, 50% with 15–21, 68% with 22–28. No late-opening
   account has more than 40 days at any forecast.
5. **ETS is the better forecast in two places.** After a job loss its error is lower ($612
   against $657), because a pay stream that has stopped is still scheduled (step 8). On
   cold-start rows its error is lower too ($717 against $806), though it catches fewer. Its
   range is also nearer the target over all forecasts: 0.75 against 0.73.
6. **The stated chance is too high where it matters.** In 10 equal bins, 7 of the 9 bins
   above 10% are off by more than 10 points. The worst: shown 76%, happened 59%. Before fix
   1 it was 5 of 9, and the worst was 21 points (shown 87%, happened 66%). Fix 1 did repair
   the bottom of the scale: shortfalls after a stated chance of exactly 0 fell from 489
   (12.3%) to 35 (0.9%). Stage A reports this; Stage B row 4 fixes it.
7. **Freelance error is mostly timing noise.** The generator pays freelancers with the same
   chance every day. A forecast that knew every bill, every paycheck and the typical size of
   other flows, but not the day they land, would still be off by $688 on the standard set
   (estimate). The simulation's $800 is 1.16 times that. Other income types sit at 1.3 to
   2.2 times. So T4 guards the error and gates the range instead.
8. **Fix 1 did its job on ordinary accounts.** Control coverage went from 0.71 to 0.82 with
   the error unchanged. At 0.05 it doubled false alarms: control 0.37 to 0.78, and hourly
   to 1.26, over the cap (1.14 with `run.py`'s pool, 1.16 pooled over the scored accounts).
   That is why the rule is 0.10. Details: `ml-forecast-followup.md`.
9. **`run.py` no longer crashes on accounts with no income** (PR #5; T5c). The last crash,
   a forecast date before the account's first transaction, is fixed (2026-12-09, ahead of
   step 5): `run.py` says there is no history before that date, and `--save` writes nothing.
10. **The refresh no longer loses rows; one layout still changes the message.** `merge_into`
    now matches rows (T5b). In the payment-app layout the description is rebuilt from three
    columns, the cleanup rules no longer match it, and the detector finds extra streams: 8
    against 6 in one case (step 6).
11. **A late opener still gets a different forecast in a batch than alone.** The batch fills
    90% of its simulated days from its first open week; alone, 38%. The stated chance moves
    by more than 0.2 in 5.4% of late-opener forecasts (review run). Step 5. **Fixed
    2026-12-09** (`ml-account-streams.md`): each account draws from its own streams and
    its own open days, and 60 accounts, 10 of them late openers, give equal forecasts
    alone, in chunks and in one batch.
12. **`main` has two reference populations. Only their window moves the numbers.** They
    differ in seed, window and spending settings. All five rows below pass T1 in 15 of 15
    groups and T2 in 14.

    | Pool | Control coverage (T3) | Freelance control coverage (T4a) | Control false alarms | Seasonal caught | `cold_start` caught |
    |---|---|---|---|---|---|
    | Proposed: standard config, seed 4242, the set's own dates | 0.817 | 0.764 | 0.40 | 62.8% | 41.3% |
    | `ablate_range.py`'s pool, behind the recorded measurements: as proposed, but spending at the generator's built-in 0.80–1.08, not the standard config's 0.75–1.02 | 0.819 | 0.766 | 0.40 | 63.9% | 45.0% |
    | `run.py`'s window, the 180 days ending on the forecast date, with seed 4242 | 0.790 | 0.730 | 0.33 | 61.8% | 40.2% |
    | `run.py` today: that window, seed 42 | 0.796 | 0.732 | 0.35 | 62.3% | 42.9% |
    | The report today: the scored accounts themselves | 0.815 | 0.758 | 0.43 | 71.7% | 53.4% |

    - The window moves the range by about 0.03, and T4a from pass to fail. The seed moves
      it by 0.006 and the spending settings by 0.002. A pool with as much history as the
      accounts it calibrates gives the wider, more honest range.
    - Pooling over the scored accounts reads seasonal 9 points and cold start 12 points
      higher. That is the scored set tuning on itself.
    - Seed 42 is also the standard set's seed. `run.py`'s pool is that set's first 300
      accounts drawn again over a shifted window: the same income types, and total income
      that correlates 0.99. On the standard set, `run.py` calibrates on near-copies of the
      accounts it forecasts.
    - Step 9a. **Fixed 2026-12-09** (`ml-one-pool.md`): one population,
      `ml/configs/synth_reference.yaml`, on both roads, with its dates fixed in the config
      (2026-06-01 for 180 days); a saved `run.py` forecast equals the batch row for 60
      accounts on 3 dates.
13. **Three scratch tries did not lift freelance coverage** (step 9b). A calibration of its
    own for accounts with no detected pay stream gave 0.760. That flag marks 84–91% of
    freelance forecasts and at most 13% of any other type's. A look-back of 112 days with a
    28-day half-life gave 0.756; 84 days gave 0.760. Today's 0.764 stands. Not tried: a pool
    larger than 300 accounts for the calibration.

### 7.5 Evaluation design

- **Backtest.** Rolling origin: a forecast every 7 days from day 60, each using only data up
  to its date, each scored on the 14 days after it (`eval/backtest.py`).
- **Hold-out.** Time: always. Accounts: the gate seed is fresh, picked after the freeze, used
  once. Income types: tipped and seasonal never fit or accept anything. So every step that
  changes the forecast is accepted on Table A alone. Its pull request shows Table A before
  and after, and "accepted on Table A" is recorded there (owner: me). Only then is the
  script run with `--held-out`, and Table B is added. Table B decides nothing. Rehearsals
  and the gate run print every group; a held-out row in a rehearsal can prompt only a
  general fix, accepted on Table A like any other. Scenarios are not held out. The report
  says what was held out (ML-S15).
- **Segment review.** Every report prints the 7 income types, and the control group by
  income type, with counts and account-level intervals.
- **Counts.** Intervals are resampled by account, 2,000 times, with a printed seed. At
  least 400 shortfalls behind a gated rate; under 100 prints "too few to judge" (ML-A3,
  ML-S18). ML-S18 also lists a salaried-only run and a cold-start-only run. This gate needs
  neither: all salaried accounts together held 765 shortfalls in the gate-size batch, and
  cold start is reported, not gated. Cold start by stage is measured in Stage B (its step
  9).
- **Reliability table.** The stated 7-day chance against what happened, 10 equal bins, with
  counts (ML-A5). Reported, not gated.
- **Forward scoring.** The pilot saves each forecast before its outcome is read, then scores
  it once the outcome exists (ML-A6, requirement M3). ML-A6 asks that the result equal the
  backtest. Today it cannot: the batch draws 500 paths for all accounts from one random
  stream, `run.py` draws 1,000 for one account, and the two use different pools. After
  steps 5 and 9a an account gets the same paths from the same pool on both roads, and T5d
  asks for equality.
- **One cause per row.** Scenario rows overlap. The one-scenario runs of ML-A4 separate
  them. **Decided 2026-12-10:** they wait until after the review, as cross-ml-platform.md's
  ML-A4 row has it; running them at rehearsal 1 would need a new file under the frozen
  `ml/configs`. The gate does not need them.
- **Not too easy.** Repeat last week must stay under 60% caught on the gate set (ML-S16).
  The other half of that check, an oracle that must pass, is built in Stage B (its step 4).

### 7.6 What Stage A changes in the models

| Change | Step | Why | What it leaves to Stage B |
|---|---|---|---|
| Merged already: the wider range (fix 1) and the shared 0.10 | PR #4, PR #5 | T3 failed at 0.71 | The range on scenario accounts (row 5); the stated chance (row 4) |
| The report and the message follow the one rule | 3 | Findings 2 and 3 | A threshold per cold-start stage (Stage B, 7.6) |
| The same forecast alone or in a batch | 5 | Finding 11 | Priors for short histories (row 3) |
| No "on track" under 60 days of history | 7 | Finding 4 | Pooled priors that catch those shortfalls (row 3) |
| Stop scheduling a pay stream that has stopped | 8 | Finding 5 | Trained models that learn income changes (row 2) |
| One pool, one calibration, the same draws on both roads | 9a | Finding 12; T5d | A feature store and a registry |
| A margin on freelance coverage | 9b | T4a passes by 0.014 | Segment calibration (row 6) |
| Nothing for expense clusters | — | Partly a hard limit | Row 2, and a cushion line in the app (its 7.7) |

### 7.7 LLMs
None in Stage A. The message is a template, and `llm_normalize` is a stub that nothing
calls. When Stage B adds LLM text, it may only reword computed numbers; this template is the
baseline it must match.

## 8. Compliance and legal
No real person, data or money is involved, so no regulation for real customers applies
(cross-compliance.md, lead). No lawyer review is needed for this stage. What applies:

| Rule (cross-compliance.md) | What it means here | Who, by when | Blocked until done |
|---|---|---|---|
| CO-A4: no real person's data, ever | The importer runs only on files the export writer made. No real export is imported, yours included. Step 4 turns the rule into a check: no dataset id, no import and no forecast (proposed) | You approve the wording of data rule 1 in step 12's review, 2026-12-18; agents keep it | Running the importer on any file the generator did not write |
| CO-A1, CO-A2: labelled synthetic | The gate report and the review record carry ML-S17's sentence and a dataset id. Every saved message names its dataset in its own first line, so the label goes wherever the text is copied | Agent, steps 1a and 4 | Showing any number outside the repo |
| CO-A3: stale wording | All six places CO-A3 lists are fixed in step 12 (section 10) | Me, pull request on 2026-12-17 | **CONTINUE** (section 2) |
| CO-A6: no real bank or brand | Export files copy column layouts only, named `L1`–`L7`. Nothing marks a file as a bank's: no bank name in a header or file name, no logo, no account or routing number. This plan names no bank. Step 1b replaces the two lender names in generated descriptions. Other real company names there, and the bank names in the importer's own notes, stay until you decide (decisions 1 and 2 there). Until then the pack and the saved messages can show those names as plain text, on your laptop only | You decide; an agent sweeps | Attaching a public domain (not this stage's work) |
| CO-A5: no outside data about people | Nothing is downloaded to make the pilot "more real" | Standing rule | Using an outside source |
| Model risk, Stage A row | The model index in cross-ml-platform.md is the inventory. Results carry the limitation line. Gate numbers come from the gate protocol (ML-A2) | Me, at the review | **CONTINUE** (section 2) |

CO-A7 (our own name) and CO-A8 (vendor terms) belong to the demo: the pilot adds no page,
no name and no vendor.

`docs/compliance/stage-a-consent-and-privacy.md` is not needed while all users are
synthetic. It is kept as a record of the first plan (decision 0003).

## 9. Security and fraud
Stage A adds no deployed surface, no secret and no money. The demo's threats (FR-A2 to FR-A6)
belong to the demo and to cross-fraud-and-risk.md. The threats this stage adds:

| Threat | Control | Shared detail |
|---|---|---|
| A real export is imported out of habit. The README still explains how | Step 12 removes that section. From step 4 the importer and `run.py` stop on data with no dataset id (proposed). The data guard keeps `.csv` and `data/` out of git | FR-A7, CO-A4 |
| Pilot files are committed by accident | They are written under `data/pilot/` or a temp folder. `.gitignore` and `scripts/check_no_data.py` (pre-commit and CI) block them. No step weakens the guard | Rules table in cross-fraud-and-risk.md |
| A generated export is taken for a bank's file | No bank name in a header or file name and no account number in any file; a manifest beside every set; the first line of every saved forecast names the dataset | CO-A6 |
| The gate number is bent: tuned on the gate seed, the generator edited to pass, or re-run until it passes | You pick the seed after the tag. One run. The gate command refuses the ten seeds already used, except as a marked rehearsal. The report prints the tag's commit and the dataset ids. Tests pin a checksum of generated data and the seed-42 row (steps 1b and 11), so a change to the generator or the forecast must be explained in its pull request | FR-A9, ML-S13, ML-S15 |
| An agent does damage or merges its own work | Agents work on branches and open pull requests. You review each one. No step needs a deploy token or a vendor key | FR-A8 |
| A secret or an account-like number reaches git | No step needs a secret. Generated data holds no account numbers. The guard blocks digit runs of 13–19 | FR-A1 |
| Fraud | None at this stage: no sign-up, no account, no money. Attack personas start in Stage C | cross-fraud-and-risk.md |

**Security review.** On 2026-12-21 every Stage A row of cross-fraud-and-risk.md is checked
against the code and the settings (owner: me; its step 5). The result goes into the review
record (step 13), and you read it at the review.

## 10. Build steps
Merged already, so not steps: the ML half (tag `stage-a-v0.1`), the importer and `run.py`
(PR #1), the harder scenarios and their report (PR #3), fix 1 (PR #4), its follow-up and the
shared threshold (PR #5). Each step below is what is left after them.

Sizes are estimates of agent work: S is up to half a day, M about a day, L about two days.
You review every pull request (`.github/CODEOWNERS` names one owner).

| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1a | **Gate report and its script.** `eval/scenarios.py` gets the flags, rows and counts listed below. `ml/scripts/acceptance_table.py` runs it on the eight development seeds, by the recipe in 7.3. Done when the script reproduces Table A and control coverage by income type (7.3) from `db47bf4`'s forecast code: counts equal, rates to the printed digit | agent | M | — |
| 1b | **Dataset id.** In `data/synth.py`: a version string and a `manifest.json` writer (ML-A1); a CI test that compares a checksum of 30 generated accounts with a committed value (ML-S13); the two lender names in the car-loan bill, and the five strings in cross-compliance.md's CO-A6 finding 1, replaced with invented ones. Done when Table A is unchanged after the rename. Notes below | agent | S | 1a |
| 2 | **Export writers** (ML-S2). **Built 2026-12-10** (`ml-exporters.md`): 420 of 420 files round-trip to the cent. `data/exporters.py`: one writer per layout the importer reads, `L1`–`L7`, full and partial files. No bank name in a header, file name, test or record; the account-number column that one layout has is written empty. Test: 60 generated accounts × 7 layouts come back equal to the cent. Files go to a temp folder | agent | M | — |
| 3 | **The report and the message follow the one rule.** **Built 2026-12-10** (`ml-one-rule.md`). `eval/scenarios.py` scores `DEFAULT_THRESHOLD` and stops picking its own; what the control group would have chosen is printed as a check. The message warns on the 7-day chance only and shows the 14-day chance as a line (decision 3). The constant's comment already says every report uses it; this step makes that true | agent | S | 1a |
| 4 | **Forecast record and dataset id.** **Built 2026-12-10** (`ml-forecast-record.md`): the id goes manifest -> `dataset.json` -> the record; the importer and `run.py` stop without it; Table A unchanged. `run.py --save` also writes `<date>.json`. A saved file is never overwritten, so `latest.txt` goes. The text starts with a line naming the dataset. The id travels with the data: the export writer copies the manifest beside its files, the importer copies the id into the participant folder, and the importer and `run.py` stop when it is missing (proposed, decision 12; CO-A4, FR-A7) | agent | M | 1b, 2, 3 |
| 5 | **The same forecast alone or in a batch.** In `simulate_forecast`, every random draw for an account comes from that account's own stream, and its past weeks are drawn evenly from its own open days. `run.py` answers "no history before this date" in plain words when the date precedes the first transaction. Test: batch equals alone, given the same pool, paths and seed. Details below | agent | M | 1a |
| 6 | **Payment-app layout.** **Built 2026-12-10** (`ml-payment-layout.md`): one message in all 7 layouts. The cleanup rules match the descriptions the importer rebuilds for that layout, so its streams and its message equal the other six layouts'. Test: one account through all 7 layouts gives one message. A second test pins the merged refresh fix: a row that posts late is kept | agent | S | 2 |
| 7 | **Short-history message.** **Built 2026-12-10** (`ml-short-history.md`): on accounts that opened late, 0 of 189 shortfalls now come right after "on track" (116 after step 3). `weekly_message` takes the days of history; `run.py` and the demo pass it. Under 60 days of history the message says how much it has and never says "on track" (wording from decision 6). Tests | agent | S | 3 |
| 8 | **Lost-pay rule.** **Built 2026-12-10** (`ml-lost-pay.md`): job-loss mean error $520 against ETS's $631; T2 passes 13 of 13. `scheduled_flows` stops scheduling a pay stream once it is overdue by more than one period plus its tolerance. Done when, on Table A, mean error after a job loss is below ETS's ($681 against $631 today) and no row that passes T1 or T2 today fails it | agent | M | 1a |
| 9a | **One pool, one calibration, the same draws on both roads.** Scope listed below. Done when a saved `run.py` record equals the batch row for 60 accounts on 3 dates (T5d's line); the report at 12,000 accounts runs in under 30 minutes; and a `run.py` forecast takes under 0.1 seconds after the first of a date (0.52 today; 6.2 for the first; review run). Accepted on Table A: T1 13 of 13, T3 and T4a in their band | agent | L | 1a, 5 |
| 9b | **Freelance coverage.** Raise freelance control coverage on Table A from 0.764 to 0.77 or more, with T3 in its band and T1 at 13 of 13. Three tries have failed (7.4, finding 13); the next is a larger pool for the calibration | agent | M | 9a |
| 10 | **Pilot replay.** **Built 2026-12-10** (`ml-pilot.md`): on seed 1207 at 12,000 accounts, T5a–T5e all pass (3,430 of 3,430 files; 6,682 of 6,682 participant-weeks), in 3 minutes 17 seconds with `--jobs 8`. `eval/pilot.py`: draw the panel; date by date, write each export, import it and run `run.py --as-of --save`; score from saved records; run checks T5a–T5e; build the reading pack. It calls the two tools' own `main()` inside one process, and goes date by date because `run.py` keeps statistics for 8 dates. A test runs the two command lines themselves for 7 participants, one per layout. Done when the whole replay takes under 30 minutes on a laptop | agent | L | 2, 4, 5, 9a |
| 11 | **Gate config and one command.** **Built 2026-12-10** (`ml-gate.md`): a rehearsal on seed 11 at 12,000 accounts passes T1–T5 and writes the table in 8 minutes 41 seconds with `--jobs 8`, peak 28 GB; its first run found two one-in-6,585 defects in the replay's path, both fixed on this branch. `ml/configs/synth_gate.yaml`. `python -m shortfall_ml.eval.gate --seed N` runs the report and the replay on the laptop, in `ml/.venv` (section 12, the "Where gate numbers are made" row), and writes one table: T1–T5, pass or fail, with counts, intervals and dataset ids for all 15 gated groups and the two that are not gated. It refuses seeds 42, 4242, 1207 and 11–17 unless run with `--rehearsal`, which marks the output as a rehearsal. A test pins the seed-42 row (FR-A9) | agent | M | 1a, 10 |
| 12 | **Docs: the stale-wording sweep** (CO-A3), in all six places listed below. **Built 2026-12-10** (`docs-stale-wording.md`): docs, comments and docstrings only; flag and folder names, bank layout labels and company names left as decision 11 and CO-A3 say | me | S | 10 |
| 13 | **Review record.** `docs/decisions/<next number>-stage-a-review.md`: the gate table, the outcome, what follows. The same pull request removes `stage-a-forecast.md` and updates the index row in `README.md` | me | S | 11 |

Each step is one branch and one PR.

**Step 1a adds to `eval/scenarios.py`:**

- `--seed` (repeatable), `--threshold` and `--reference`, so one command scores any seed at
  the shared rule against the reference population. Until step 9a moves the pool into
  `forecast/reference.py`, the report builds it itself, as the recipe in 7.3 says.
- All three methods, with ETS moved to the simulation's false-alarm rate.
- Rows for all forecasts, the 7 income types and the control group by income type.
- For each rate: its count, its 95% interval resampled by account, and "too few to judge"
  under 100 shortfalls.
- The reliability table in 10 equal bins, detection scores, the dataset id and ML-S17's
  sentence.
- Table A by default, and Table B only with `--held-out` (7.5).

**Step 1b:**

- The two lender names go whatever cross-compliance.md's decision 1 says about the other
  names.
- The five strings (cross-compliance.md, decision 1, decided in part) go with them.
- The rename changes generated descriptions, so the version moves to 1.2.0 under ML-S13's
  rule (cross-ml-platform.md, decision 3, decided).

**Step 5:**

- The stream is keyed by seed, forecast date and account id. That is why a participant
  keeps its generated account id (section 4).
- The test compares P10, P50, P90 and both chances for 60 accounts, 10 of them late
  openers, forecast in one batch, in three chunks and one at a time.
- Accepted on Table A: T1 13 of 13, T2 failing only after a job loss as today, T3 and T4a
  in their band.

**Step 9a:**

- `ml/configs/synth_reference.yaml` and `forecast/reference.py`: the one reference
  population, built once and read only up to each forecast date.
- Its recurring detection, shock and income-drop statistics and range calibration are
  worked out once per forecast date and cached. Today they are worked out for every
  forecast: that is the 0.52 seconds, about an hour for 6,707 participant-weeks.
- `run.py` and the report both read it. The report stops pooling over the accounts it
  scores. `run.py` stops building seed 42.
- Both roads draw 1,000 paths, `run.py`'s number today, with the same seed, from step 5's
  streams. The batch runs in chunks of 1,000 accounts, so its peak memory is about 5 GB
  instead of 22 (estimate from the gate-size batch). If the report still takes over 30
  minutes at rehearsal 1, both roads drop to 500.
- The pool's dataset id is printed by the report and saved in every record.

**Step 12 covers** all six places in cross-compliance.md's CO-A3 table, with the fixes that
table gives:

1. Root `README.md`: the stage table, which still says "20 people" and "pay $5/month";
   "Forecast a real participant" becomes "Run the synthetic pilot"; data rule 1.
2. The consent note, `docs/compliance/stage-a-consent-and-privacy.md`: its new first line.
3. Decision 0002: one line at the top.
4. The memo: one line at the top.
5. Comments in `docker-compose.yml`, `.dockerignore` and `.gitignore`.
6. Docstrings in `run.py`, `data/importers.py`, `data/schema.py` and their tests.

That file's step 4 points here and opens no pull request of its own: step 12 is the one
pull request for all six places.

**Day by day.** Agents may build on an open pull request's branch; merges happen in order.
The first replay, both rehearsals, the tag and the gate run are owned by me. Each run is one
command in the repo's checkout on your laptop; the command line and its output go into the
pull request or the review record. Rehearsal 2 runs the way the gate run will: on the
laptop, in `ml/.venv` installed from `requirements/dev.lock`. The Docker VM has 8 GB and a
gate run peaks at about 28 GB, so the `test` container is not the gate path (section 12,
the "Where gate numbers are made" row, settled 2026-12-10). A 120-account smoke run in the
container stays documented in ml-gate.md as a smoke test only. The tag is created once you
approve it.

| Date | Work | You | Checkpoint |
|---|---|---|---|
| Tue 12-08 | This plan | Read it | — |
| Wed 12-09 | Steps 1a, 1b, 2 and 5 start. They need no decision | — | — |
| Thu 12-10 | Pull requests for 1a, 1b, 2. Steps 3 and 6 start | Decisions due today (section 13) | Step 1a reproduces Table A |
| Fri 12-11 | Pull requests for 3, 5, 6. Steps 4, 7, 8 and 9a start | Review 1a, 1b, 2. Decisions 6 and 12 | 1a, 1b and 2 merged |
| Sat 12-12 | Steps 4, 7, 8, 9a. Step 10 starts | Nothing asked | Last day for step 5's "batch equals alone" test to pass |
| Sun 12-13 | Pull requests for 4 and 7 | Nothing asked | — |
| Mon 12-14 | First replay of the panel (me): 490 participants drawn from seed 1207 at 12,000 accounts | Review 3, 4, 5, 6, 7 | **1.** The replay runs end to end. T5's numbers are known |
| Tue 12-15 | Pull requests for 8, 9a, 10: merged early (8: PR #17, 2026-12-09; 9a: PR #14, 2026-12-09; 10: PR #24, 2026-12-10). Steps 9b and 11 start; 11 merged early (PR #25, 2026-12-10) | — | — |
| Wed 12-16 | Rehearsal 1 (me): the report and the replay on seed 11 at 12,000 accounts. Run sheet: [ml-rehearsal-1.md](ml-rehearsal-1.md) | Review 8, 9a, 10 | **2.** Every test has a number at gate size. Step 8 is in or out of the freeze |
| Thu 12-17 | Fixes from rehearsal 1. Pull requests for 9b, 11, 12; 11 and 12 merged early (11: PR #25, 2026-12-10; 12: PR #23, 2026-12-10). The pack is built | — | — |
| Fri 12-18 | Rehearsal 2 (me): the gate command with `--rehearsal`, on seed 12 at 12,000 accounts | Review 9b, 11, 12. Read the pack (75 minutes) | **3.** Go or no-go for the freeze. Step 9b is in or out. **Go, decided 2026-12-11; 9b cut** |
| Sat 12-19 | Tag `stage-a-v0.2` (me). CI green | Approve the tag (10 minutes) | Freeze |
| Sun 12-20 | Spare day. Nothing planned | — | — |
| Mon 12-21 | The gate command, run once with your seed (me). The security review (section 9). Step 13 drafted | Pick the seed | The gate table |
| Tue 12-22 | Review | Decide. Review 13 | CONTINUE, ONE RETRY, HOLD or KILL, recorded |

**Where this is tight.**

1. 15 pull requests in 11 days, all reviewed by one person, plus up to three from the cross
   files' own steps (cross-compliance.md, steps 1 and 3; cross-fraud-and-risk.md, step 1).
   Four days ask for 3 to 5 reviews. If a review takes more than a day,
   the freeze slips. The review date does not.
2. Steps 5, 8, 9a and 9b all change the forecast, and their effects interact. Each is
   accepted only against Table A from step 1a. If step 1a has not reproduced Table A by
   2026-12-11, checkpoint 1 moves with it.
3. Step 5 changes how every forecast is drawn, and step 9a and the replay build on it. If
   its test is not passing by 2026-12-12, they move with it.
4. Step 8 has not been tried. Step 9b has no working idea yet.
5. There is one spare day. A wrong line found in the pack on 2026-12-18 uses it.

**What is cut first.** Only steps 8 and 9b can be cut. If step 8 is not merged by
2026-12-16, or step 9b by 2026-12-18, the freeze happens without it.

- Without step 8, T2 fails after a job loss as a known miss. The result is ONE RETRY, and
  the step is finished in those days. This is the most likely way the date is missed.
- Without step 9b, T4a goes to the gate with no margin: 0.764 on development seeds, 0.772
  on the gate-size batch.
- Steps 1a, 1b, 2 to 7, 9a and 10 to 13 are never cut. Without them the gate cannot run, or
  CONTINUE cannot be declared and recorded. Fix 1 is in the tag whatever is cut.
- If a never-cut step is late, the freeze moves into the spare day. Past that, no gate run
  happens by 2026-12-21 and the result is HOLD.

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Vendors, hosting and data for the pilot | $0 | $0 | Nothing is bought. The generator, a laptop and the existing CI are enough |
| Legal | $0 | $0 | cross-compliance.md, costs: no review is required |
| Compute for one gate run | $0 | — | A laptop. Measured at 12,000 accounts and 500 paths: 2.2 minutes to generate, 5.2 for the simulation. At 1,000 paths the simulation's share about doubles (estimate). ETS adds about 11 minutes (estimate: 28 seconds for 500 accounts, measured, scaled up). The replay's target is under 30 minutes (step 10). About an hour in all (estimate) |
| CI minutes on GitHub Actions | Not known | Not known | The plan and its allowance cannot be seen from the repo. The gate runs on a laptop, so CI grows only by the new unit tests. Decision 13 |
| Agent work for 15 pull requests | Not known | — | No price is recorded in the repo. Decision 13 |
| Your time | About 9.25 hours | — | Estimate: 15 reviews at 20 minutes, 1 hour of decisions, 75 minutes on the pack, 3 checkpoints at 20 minutes, 1 hour for the seed and the review. The compliance decisions add about 2 hours (cross-compliance.md, costs) |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| Every number describes the generator, not people | A pass shows the forecast handles `synth.py`, nothing more | Nothing in this project (decision 0003). Reduced by a fresh seed, 2 held-out income types and 6 scenarios | Stated on every report from step 1a |
| The two hardest groups sit outside the gate: cold start 41%, expense clusters 42% | Stage A can pass while failing both | Decision 2. Gating them needs a low-cushion warning; in trials before fix 1 it cost about 11 to 15 extra false alarms for each extra shortfall caught (estimate) | 2026-12-10 |
| T1 already passes on development seeds | The gate may look easy | It is checked on a fresh seed with a frozen rule, and T2, T5d and T5e fail today | 2026-12-21 |
| Seasonal is the closest gated group: 62.8% (56–70%) on development seeds, 69.7% (66–73%) on the gate-size batch. It is held out, so no step may be tuned on it | T1 can fail there: ONE RETRY, with only general fixes allowed, and KILL on a second miss | The gate run. A second miss comes to you with the numbers before KILL is recorded | 2026-12-21 |
| T4a and T5d sit at the noise edge. T4a: 0.764 on 79 accounts (±0.017) against a 0.75 line. T5d: two seeds alone disagree on 0.9–1.3% of warn decisions | T4a can fail on the gate seed by chance: ONE RETRY. A T5d line under 100% would pass or fail on noise | T4a: step 9b asks for 0.77, and the gate set has about 3 times the accounts (±0.010 on seed 11). T5d: equality, which steps 5 and 9a make possible | 2026-12-18 |
| `main` has two reference populations (7.4, finding 12) | The two roads cannot agree, and the range reads 0.80 through one and 0.82 through the other | Decision 4; step 9a | 2026-12-10; 2026-12-16 |
| The gate-size batch has run once, in scratch, at 500 paths and without ETS; the committed command never has. It took about 19 seconds and 11.1 GB a forecast date (15 seconds and 10.7 GB in the review run), and about double at 1,000 paths | The gate run may not fit a smaller machine or a container's memory limit, and that shows only at the rehearsals | Step 9a's chunks of 1,000 accounts and its 30-minute line; rehearsal 1, then rehearsal 2 in the gate run's own setting | 2026-12-16; 2026-12-18 |
| Step 5 changes how every forecast is drawn | Every number in 7.3 moves a little. A bug there spoils each later acceptance | The "batch equals alone" test; Table A before and after in the pull request | 2026-12-12 |
| The lost-pay rule (step 8) has not been tried | T2 keeps failing after a job loss: ONE RETRY | Step 8 on Table A | 2026-12-16 |
| The stated chance is up to 17 points too high, and the message quotes it | A reader is told 76% when 59% is true | Not fixed in Stage A; the reliability table reports it; Stage B row 4. Your call whether the message keeps showing the number (decision 3) | 2026-12-10 |
| Tuning to the test: the 8 development seeds are reused for every fix | Development numbers drift upward | The gate seed is fresh and used once. Steps are accepted on Table A; held-out rows are printed afterwards. Rehearsals use development seeds only | 2026-12-21 |
| Where gate numbers are made. cross-ml-platform.md proposes the repo's `test` container, pinned by digest (its decision 16; FR-A3, due 2026-12-19). No lock file or pinned image exists yet | One commit can give different late digits on two machines. A container can also cap memory below what the batch needs | Rehearsal 2 runs the way the gate run will. **Settled 2026-12-10:** the lock files and the pinned image are merged (FR-A3, PRs #31 and #32), but the Docker VM has 8 GB and a gate run peaks at about 28 GB, so rehearsals and the gate run on the laptop in `ml/.venv`, installed from `requirements/dev.lock` (ml-gate.md, "Where the gate runs"). Only ETS figures can differ from the container, in the last digit | 2026-12-18 |
| Other plans quoted this plan's first draft, measured before fix 1: cold start 44.4%, the stated chance up to 18 points, `ml/configs/alert.yaml`, a T5d tolerance | A reader finds two numbers for one thing | The consistency pass of 2026-12-09 changed the other files to 7.3's figures, the constant in `risk/shortfall.py` and T5d's equality. Step 1a's script becomes the one source for any later change | Done 2026-12-09; checked again before the plans are merged |
| The recorded table in `ml-hard-scenarios.md` predates both fixes | Its scenario rows are flattered (7.4, finding 1) | Step 1a adds a dated note there that points to Table A | 2026-12-11 |
| The importer is only ever tested on our own writer's files | Shared blind spots stay hidden | Nothing: CO-A4 forbids real exports. Reduced by building the writers from the layout notes in the importer's docstring, in a pull request that does not touch the importer | Step 2 |
| Real company names in generated descriptions; bank names in the importer's notes, its tests and the README | Decision 0003 says never imitate a real bank or brand | Step 1b replaces the two lender names. Everything Stage A adds says `L1`–`L7`. The rest: decisions 1 and 2 in cross-compliance.md | Before a public domain is attached |
| One reviewer for 15 pull requests; no second reviewer | The freeze slips, or reviews get thin | Decision 9: your hours on the calendar's days. Otherwise steps 8 and 9b leave the freeze | 2026-12-10 |
| Is `main` protected: required review and passing CI? | An unreviewed merge could reach the tag | You confirm the setting (FR-A8; decision 9) | 2026-12-10 |
| The second review, 2027-01-05, follows the holidays | ONE RETRY stalls | You confirm or move the retry's three dates (decision 1) | 2026-12-10 |
| The demo runs the same forecast code; steps 3, 5, 8, 9a and 9b change its numbers | The demo's pages show new figures | The demo's CI job must pass on each pull request; its plan owns its numbers | Each pull request |
| Agent cost and CI minutes are not known | No budget line can be checked | Decision 13 | 2026-12-10 |

## 13. Decisions needed from you
Each decision has a proposed answer and a date. If nothing is said by the date, the proposed
answer stands and the work goes on. Due 2026-12-10: decisions 1, 2, 3, 4, 5, 7, 9 and 13,
and the first two parts of 11.

- [x] **1.** **Decided 2026-12-10:** as proposed. Agree the gate: tests T1–T5, the two records CONTINUE also needs, the four
  outcomes, and the retry's dates: tag 2027-01-02, gate run 2027-01-04, review 2027-01-05
  (proposed). Due 2026-12-10.
- [x] **2.** Gate reading: `cold_start`, `shock_cluster` and the stated chance are named
  known failures, picked up by Stage B rows 3, 2 and 4 (proposed). Or all 17 groups are
  gated, which needs a low-cushion warning in Stage A and many more false alarms.
  Measured 2026-12-09 (`ml-cushion-trial.md`, 8 hard sets): each extra shortfall caught
  costs 11 to 22 false alarms, and no cushion rule brings expense clusters to 60% with
  control under 1.0 false alarm per user per month. **Decided 2026-12-09: as proposed.**
  `cold_start`, `shock_cluster` and the stated chance are named known failures in the
  review record, and Stage B rows 3, 2 and 4 pick them up. Every other group is gated.
  The cushion rule stays off. cross-ml-platform.md follows this answer.
- [x] **3.** **Decided 2026-12-10:** (b) and (c) as proposed: "Heads up" on the 7-day chance only, the 14-day chance as a plain line; the chance stays a percentage and the review record says it reads high. Built in step 3. The alert rule.
  - (a) **Taken.** The threshold is 0.10: you chose it (`risk/shortfall.py`, PR #5). The
    rule this plan proposed gives the same answer: the lowest value on the 0.05 grid with at
    most 0.5 false alarms per user per month on the development control group. There it
    reads 0.40 at 0.10 against 0.78 at 0.05; the review run read 0.36–0.43 against
    0.72–0.79 across pools.
  - (b) "Heads up" on the 7-day chance only, with the 14-day chance as a plain line
    (proposed). Or keep both warnings and count both. Due 2026-12-10.
  - (c) Keep showing the chance as a percentage although it is up to 17 points too high,
    and say so in the review record (proposed). Or show words until Stage B row 4 passes.
    Due 2026-12-10.
- [x] **4.** Fix 1 and the pool.
  - (a) **Taken.** Fix 1 is merged (PR #4, PR #5) and on by default. It is in the tag
    whatever is cut, and the review judges it (cross-ml-platform.md, decision 1).
  - (b) One reference population for every pooled statistic and the range calibration, on
    both roads: `ml/configs/synth_reference.yaml`, the standard config at 300 accounts on
    seed 4242, over the set's own 180 days, read only up to each forecast date; never the
    accounts being scored (proposed). The window is the part that moves numbers: with
    `run.py`'s window T4a fails at 0.73 (7.4, finding 12). Seeds 42, 4242, 1207 and 11–17
    are barred as gate seeds. ML-S15's rule 5 would also allow the scored accounts' own
    past; cross-ml-platform.md, decision 15, proposes the reference pool for every gate.
    **(b) decided 2026-12-09:** the set's own dates, and built (PR #6, PR #7).
    `reference_population(start, end)` in `forecast/reference.py`; `run.py` passes the
    participant's first and last transaction dates.
    **Changed by step 9a, decided 2026-12-10 (PR #14 merged, accepted on Table A):** the dates are fixed in
    `synth_reference.yaml`, 2026-06-01 for 180 days, the dates of every set made from the
    hard and gate configs. A participant's own first and last dates gave a late opener a
    different pool than the batch, so the two roads could not agree. `run.py` now refuses
    a date outside those 180 days (`ml-one-pool.md`).
- [x] **5.** **Decided 2026-12-10:** as proposed. At 8 jobs the report needs about 29 GB (`ml-one-pool.md`). Gate set: 12,000 accounts, and you pick the seed on 2026-12-21, after the tag
  (cross-ml-platform.md, decisions 2 and 4). Due 2026-12-10.
- [x] **6.** **Decided 2026-12-10:** the wording as proposed, and 60 days as the line. The wording under 60 days of history (section 4), and 60 days as the line. Due
  2026-12-11, before step 7 opens its pull request.
- [x] **7.** **Decided 2026-12-10:** as proposed. T4b (freelance mean error on the standard set) is re-measured before rehearsal 1: it has not been since steps 9a and 8. The range band 0.75–0.85 for T3 and T4, and a freelance guard (no higher than
  $814) in place of a dollar cut. Due 2026-12-10. **Re-measured 2026-12-10** on main after steps 9a and 8: freelance mean error on the
  standard set is $801, under the $814 guard, so T4b passes.
- [x] **8.** **Decided 2026-12-10:** as proposed. Read the pack on 2026-12-18: 28 participants, about 75 minutes (proposed;
  cross-ml-platform.md, decision 6, covers the 28 statements). Due 2026-12-17. **Read 2026-12-11**, early, from rehearsal 1's panel: nothing wrong found.
- [x] **9.** **Decided 2026-12-10:** about 4 hours, not 9.25: auto-merge under the written bar replaces the 15 reviews, and the compliance decisions are made. That leaves the pack (75 minutes, 2026-12-18), three checkpoints (about 1 hour: after rehearsal 1, after the pack, before the gate), the seed and the review (about 1 hour, 2026-12-21/22) and 30–45 minutes of slack. `main` requires passing CI (test, demo, docker, railway-config) and no review, since the owner cannot approve their own pull requests. GitHub refuses branch protection on a private repository without GitHub Pro, so until then the rule is kept by the merge rule, not by GitHub. Was: confirm about 9.25 hours between 2026-12-09 and 2026-12-22 for this plan's 15
  reviews. The cross files' own steps add up to three more pull requests before the review
  (cross-compliance.md, steps 1 and 3; cross-fraud-and-risk.md, step 1).
  And say whether `main` requires a review and passing CI (cross-fraud-and-risk.md,
  decision 1, asks the same). Due 2026-12-10.
- [x] **10.** **Decided 2026-12-10:** as proposed. `stage-a-forecast.md` is removed and the index row in `README.md` is updated,
  in step 13's pull request (proposed). Due 2026-12-22.
- [x] **11.** **Decided 2026-12-10:** as proposed: the two lender names only (done in step 1b); the existing importer's layout labels stay until after the review. Three decisions in cross-compliance.md touch this stage. No step waits on one.
  - Merchant names (its decision 1, due 2026-12-10): step 1b replaces the two lender names,
    as that decision proposes. "Replace them all" would wait until after the review,
    because generated data stays fixed from step 1b to the gate run.
  - Layout labels in existing code (its decision 2, due 2026-12-10): everything Stage A
    adds says `L1`–`L7` whatever the answer.
  - The wording of data rule 1 (its decision 5): approved in step 12's review, 2026-12-18.
- [x] **12.** **Decided 2026-12-10:** as proposed: the importer and `run.py` stop on data with no dataset id (step 4). The dataset-id check (step 4): the importer and `run.py` stop on data that
  carries no dataset id (proposed). It turns CO-A4 from a written rule into code. Or keep
  the written rule only. Due 2026-12-11.
- [x] **13.** **Decided 2026-12-10:** no cap. CI minutes are watched: about 18 per pull request. Agent work and CI minutes: say whether there is a cap. Neither price is
  recorded in the repo (section 11). This is a budget row, not a choice about the pilot or
  the gate. It is listed here as a proposed decision only so that your answer is on
  record, and no step waits on it. Proposed: no cap for Stage A. Due 2026-12-10.
- [x] **14.** Step 9b. **Decided 2026-12-10:** not built now. Freelance control coverage is 0.773 on Table A,
  over the 0.77 line by noise. Rehearsal 1 (2026-12-16) measures it at gate size; step 9b
  is built only if that reads under 0.77, and is cut otherwise. **Cut 2026-12-11:**
  rehearsal 1 (run early) read 0.782 (0.773–0.791) at gate size (`ml-rehearsal-1.md`).
  Draft PR #40 is closed.
