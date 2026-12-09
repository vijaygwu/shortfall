# Plan: Stage B — forecast app on synthetic linked accounts

Date: 2026-12-08 · Status: draft

Stage B turns the Stage A forecast into a deployed app that runs every night on synthetic
linked accounts, and fixes what that forecast gets wrong today. It worked if, on synthetic
users and situations the models never saw, the worst test set still has at least 60% of
shortfalls caught 7 days ahead at no more than 1 false alarm per user per month. Today the
two worst sets, cold-start accounts and clusters of expenses, are both at 41% (7.1).

All users are synthetic, for good ([decision 0003](../decisions/0003-synthetic-users-only.md);
[requirements-risk-ml.md](requirements-risk-ml.md), section 7). Every target is a proposal
for you to confirm (section 13).

Ids: "requirement M3" is in `requirements-risk-ml.md`; "platform B5" is ML-B5 in
[cross-ml-platform.md](cross-ml-platform.md); "threat B3" is FR-B3 in
[cross-fraud-and-risk.md](cross-fraud-and-risk.md); "compliance B4" is CO-B4 in
[cross-compliance.md](cross-compliance.md). "The Stage A plan" is
[stage-a-concierge-forecasts.md](stage-a-concierge-forecasts.md); T1–T5 are its gate tests.

## 1. Goal
Run the shortfall forecast as a deployed app on synthetic linked accounts, and replace its
weak parts (cold start, ranges, stated chances) with models that hold up on synthetic users
and situations they have not seen.

**Metric:** share of shortfalls caught 7 days ahead on the worst gate test set, at no more
than 1 false alarm per user per month: **at least 60%**. Where even the oracle (section 2)
catches under 75%, that set's mark is 0.8 × what the oracle catches.

## 2. Gate in / gate out
- **Gate in:**
  1. Stage A passed its exit test, T1–T5 (the Stage A plan, section 2), at its review on
     2026-12-22 or its second review on 2027-01-05. T1, the memo's bar
     ([README.md](README.md)) in each of 15 groups of fresh synthetic accounts, has no
     exception. A second miss on T2, T3 or T4 alone may be carried in by your decision;
     step 1 then writes it beside row 5, row 6 or 7.5, which test it again.
  2. You declare CONTINUE. That day is **day 0**; "day N" is N days later.

  Stage A's three known failures (its decision 2) are rows 3, 2 and 4 here. Nothing is
  built before day 0. Decisions 4, 6 and 17 are asked at the Stage A review, so steps 2, 3
  and 5 can start that day.

- **Kill / continue:** one review on **day 84**: **2027-03-16** if day 0 is 2026-12-22, the
  end of the memo's week 14. CONTINUE needs all 11 rows below; a lettered row is part of
  its row.

**How the test is run.** Nine rules, fixed now so the result cannot be bent later:

1. **Frozen generator.** Tagged `gen-v2` on day 21: income, bills, spending, scenarios,
   names, event shapes and the oracle. Every dataset id carries its version (platform S13).
   A later change needs a new version, your sign-off and a rerun of its checks (7.2). Gate
   numbers may change, in writing, until day 21; not after.
2. **A test that can fail.** Before the freeze, on open sets: the naive forecast (repeat
   last week: 26% caught today, the Stage A plan, 7.3) must fail rows 1–3, the oracle must
   clear 75% on row 1, and the baseline must fail at least one of rows 2–6. If one of these
   or a realism check (7.2) fails, nothing is frozen: the fix and the rerun come first, and
   every later date, day 84 included, moves by the days lost. Over 14 days lost comes to
   you.
3. **One rule raises a line.** A row, or a cell of row 2, that the baseline already passes
   on those open sets gains one condition: no worse than the baseline on the same gate
   users (share caught at the same false-alarm rate; for row 4, the largest gap). Rows 1
   and 5 carry it already.
4. **The oracle and the pass mark.** The oracle (step 4) runs the generator forward from a
   user's true state. It knows the settings, the schedule and every draw up to today, and
   no future random draw: not tomorrow's spending, not when a scenario starts. Its share
   caught is read at 1.0 false alarm per user per month. The **pass mark** of every
   accuracy cell (rows 1–3 and 6) is the lower of 60% and 0.8 × the oracle's share caught
   on the same users.
5. **Held-out users.** You pick the gate seeds on day 77 (platform S15). Each of the 20
   gated cells holds at least 400 shortfalls (platform S18): the gate job adds users until
   it does. With 400, a 60% rate is known to about ±5 points.
6. **Reading a line.** Every rate is printed with its count, dataset id and a 95% interval
   from a bootstrap over users (2,000 resamples, as in Stage A): one user's days move
   together. A line passes on its point estimate. A miss with the line inside the interval
   is unclear: that cell runs once more, on a new seed with twice the users, and the second
   reading is final. Read once, 20 cells would fail a good system (5 points above every
   mark) about one time in three.
7. **Frozen candidate, sealed pack.** Models, thresholds, prompts and pipeline are tagged
   `stage-b-rc` on day 77; nothing is retrained or released during the evaluation. Only
   then is the sealed pack merged: two income types and two scenarios that the model
   builders never saw (7.2).
8. **Passive scoring.** In accuracy runs the simulated users do not react to alerts: an
   alert that works would erase the shortfall it predicted (7.9).
9. **The baseline in gate runs** is the Stage A simulation with fix 1 (7.1), alerting at
   the shared threshold, 0.10. Its pooled statistics come from the reference pool: 300
   standard-config accounts on seed 4242, never the users being scored (platform plan,
   decision 15). For a comparison at the same false-alarm rate, its threshold is moved
   until its rate equals the candidate's.

**Counting rules** (daily scoring; Stage A scored once a week):

- **Shortfall:** the first day an account's end-of-day balance is below $0 after a day at or
  above $0: Stage A's event (`eval/metrics.py`), checked every day.
- **Alert:** sent on the first night the 7-day chance reaches the threshold; then none to
  that user for 7 days. **Caught:** an alert went out 1 to 7 days before the shortfall.
- **False alarm:** an alert with no shortfall in the 7 days after it. Per user per month =
  false alarms ÷ user-days at or above $0 × 30.4. "The limit" is 1 per user per month.
- **Threshold:** one per cold-start stage (7.6), set on tuning seeds as the lowest value
  that gives at most 0.5 false alarms per user per month, then frozen.

"Today" is the baseline at the shared threshold, on development seeds (7.1). A blank cell
takes the value in its group's heading row.

| # | Row | CONTINUE needs (proposal) | Today |
|---|---|---|---|
| | **Accuracy: gate job, held-out synthetic users** | | |
| 1 | Standard users: the 5 income types, cold-start stage 2 | At least 60% of shortfalls caught 7 days ahead, within the limit. No fewer caught than the baseline at the same false-alarm rate | 93% |
| 2 | Each hard set (13 cells): 7 scenarios and 2 held-out income types from the hard config (`ml/configs/synth_hard.yaml`) on new seeds, plus the sealed pack's 4 | Each cell reaches its pass mark within the limit | Lowest cell: expense clusters, 41.5% |
| 3 | Cold start (requirements C1, C2): forecasts made before cold-start stage 2 | The pass mark within the limit, stages 0 and 1 pooled. Each stage is also reported alone | 41.3% |
| 4 | The stated chance is true, for 7 and 14 days | In every tenth of the chance scale with 1,000 or more forecasts, the stated chance is within 5 points of what happened (standard users); within 10 points (hard sets pooled) | Up to 17 points too high |
| 5 | The range is honest | P10–P90 holds the real balance 80% to 86% of the time (standard users); 75% or more on the hard sets pooled and before cold-start stage 2; 60% or more in every hard cell. On each set the pinball loss is no higher than the baseline's, so a wider range alone cannot pass | Lowest hard cell: 30% |
| 6 | Segment parity | Each of the 5 income types reaches its pass mark on its own, within the limit. Lowest ÷ highest share caught is 0.80 or more | 0.87 |
| | **Explanations** | | No LLM: template only |
| 7a | Suite | 100% of suite outputs pass the figure check (200 cases × 3 runs); 0 carry a decision, a promise or advice to borrow (platform B8) | |
| 7b | Stored messages | A re-check of every stored message finds 0 figures that differ from the computed facts | |
| 7c | Checker | It catches 100 of 100 planted errors | |
| 7d | Fallback | The template replaces 5% of LLM messages or fewer over the last 28 days, shadow mode included | |
| | **System: live cohort, days 28–83** | | Not built |
| 8a | Nightly run | On time on every night but one: done within 2 hours of the scheduled start, with a forecast for every active user. On plan that is 56 nights; fewer than 42 fails the row | |
| 8b | Reconciliation | Every account's balance in the event store equals the synthetic bank's, to the cent, every night and after every fault drill. 0 events lost | |
| 8c | Rebuild | 1,000 sampled past features and forecasts rebuild to the same values (100%) | |
| 8d | Retraining | 3 weekly retrains in a row before the freeze, each with a candidate and a release report | |
| 8e | Drills | Three pass: injected income drift flagged within 7 days; kill switch back to the simulation in one run; restore from backup | |
| 9 | Speed (95th percentile, last 28 days) | Webhook answered in 1 s. Webhook to event-store rows in 60 s. Link to first forecast in 5 min. Nightly run in 10 min for the live cohort. Page served in 1 s. Replay: one night for 2,000 users in 10 min | |
| 10a | Attacks | 100% of injected attacks blocked; no threat in section 9 without a live control | |
| 10b | Cross-user reads | 0 | |
| 10c | Logs | 0 secrets, tokens, sign-in codes or account-like numbers | |
| 10d | Dataset ids | 0 stored customers without a dataset id on any night from day 28 (compliance B6) | |
| 10e | Compliance | No Stage B row open in the compliance plan's obligations table (section 8) | Open |
| | **Data for Stage C** | | |
| 11 | Data and feed | At least 1,000 counted synthetic user-months (section 6; plan: about 24,000), from `gen-v2` with its realism checks passed. The feed runs one day at a time and reacts to what the app does | 0 |

Notes. Rows 1–6 judge the system as frozen: trained models where released, the simulation
with priors and calibration elsewhere. Row 1 is a floor the baseline clears today; rows 2–6
can fail. Stage C's gate asks for rows 5 and 11
([stage-c-micro-advances.md](stage-c-micro-advances.md), section 2). Row 4: a tenth with
200 forecasts has about ±7 points of sampling error, more than its limit; 1,000 have ±3. A
smaller tenth is printed and gates nothing.

**No LLM.** If decision 8 says no, or is not made by day 35, every message is the template.
Step 31 still builds the facts object, the checker and the suite, against a stub; step 32
is dropped; row 7 is read on 7b and 7c alone. The stage can still pass.

| Result on day 84 | What we do |
|---|---|
| All 11 rows pass | **CONTINUE.** Stage C's gate opens. The app and the weekly retrain keep running |
| An accuracy row (1–6) fails | **One retry.** Up to 28 days of model work, then new seeds, a new sealed pack and a full rerun. Review on day 112 (2027-04-13). Stage C stays closed |
| An accuracy row fails the rerun | **KILL.** Stage C does not open. Trained models are switched off; the app falls back to the Stage A simulation, and you decide whether it stays up as a demo. A decision record says which rows failed, on which sets, and whether the fault is in the models or the generator. Event store, generator and harness are kept. Next comes a new memo |
| Only rows 7–11 fail | **HOLD.** A defect, not a verdict on the idea. Stage C stays closed until the row is fixed and measured again; system rows need 28 more nights. A row 7 miss also switches LLM text off. Still open on day 140 (2027-05-11), it comes to you: more time, or KILL |

## 3. Scope
- **In:**
  - A synthetic aggregator (decision 4) fed by generator `gen-v2`, which runs one day at a
    time and reacts to the app; an append-only event store in Postgres 18 (memo: "Postgres
    to start"); daily feature jobs.
  - Models: a shortfall classifier (7 and 14 days), a balance forecaster (P10, P50, P90)
    and three-stage cold start, with the Stage A simulation as baseline and fallback.
    Registry, weekly retraining, drift checks, segment review, staged rollout.
  - Computed options, LLM text that explains computed numbers, an inbox and recorded
    outbox, a mock $5/month plan, feedback labels from simulated reactions.
  - A web app with sign-in (account-takeover protection, token hygiene, encryption), an
    owner's ops view, a live cohort (real clock) and a replay cohort (fast clock).
- **Out (explicitly):**

| Out of Stage B | Picked up by |
|---|---|
| Real users, linked accounts, payments, personal data, a production aggregator connection | Nobody (decision 0003). A vendor sandbox at most |
| Advances, underwriting, limits, a ledger, mock money movement; a fairness gate (requirement G7) | Stage C |
| Identity and device signals, fraud rules, attack personas (requirements G1–G4) | Stage C (rules), Stage D (models) |
| Accounts, debit cards, real-time scoring | Stage D |
| A recommendations model | Later. Stage B only collects its labels (memo) |
| Deep sequence models, LLM agents, chat | After thousands of user-months, and only if they beat the tree models (memo premise 3) |
| Several accounts per user; rescoring during the day; paying or moving a bill for the user | Not planned |
| A mobile app | Only if decision 3 says so, under a plan of its own |

- **Limitations:**
  - Willingness to pay and retention cannot be tested: there are no real users.
  - Every result is a result about the generator. Held-out seeds and income types, the
    sealed pack and the sensitivity runs bound this; they do not remove it.
  - Simulated reactions are our own rules: feedback labels test the plumbing, not whether
    alerts help people or LLM text beats the template.

## 4. Product
**Who uses it.** Synthetic customers (section 6), driven by scripts in `services/simulator`
through the pages and endpoints a person would use. Viewers you invite see any customer's
screens read-only; every view is logged. You, the owner, have the ops view and approve each
release.

**Screens.** Every page carries the demo's banner: "Demo — fake customers, fake money, not a
real bank."

| Screen | What it shows, and what the customer can do |
|---|---|
| Sign up | Closed to the public: it needs a one-use token that only the simulator issues (compliance B7). One question: how are you paid? Gig, hourly, freelance, two jobs, salaried, other (7.6) |
| Link a bank | The synthetic bank's link page, with made-up bank names: pick an account and agree. Then the account's history arrives |
| Home | Balance. "Heads up" or "Looking steady". The chance in words and as a number: "About a 1 in 3 chance of dropping below $0 in the next 2 weeks (31%)". A chart of the last 30 days and the next 14 with the P10–P90 range; the low point; next pay and bills; the cushion line (7.7). Before cold-start stage 2: "Early estimate", never "Looking steady" |
| Alert | What is coming and when; the top 3 reasons (7.4); up to 2 computed options, such as "Moving the $45 phone bill to the 5th avoids the shortfall" (memo). Taps: "I'll do this", "I did something else", "Not helpful" |
| Bills and pay | What was detected: name, amount, rhythm, next date. Confirm, correct, remove or add |
| Plan | "$5 a month" (memo's price) and a Start button: a mock, with no card form, payment provider or money. States: trial (14 days), active, cancelled; alerts go to trial and active customers |
| Settings | Notifications on or off; disconnect the bank; delete the account. Each needs a fresh sign-in |
| Ops (owner only) | Model versions, release tables, calibration, drift, job runs, the user-month count, the gate table; approve or roll back a release. "Measured on synthetic data" on every number |

**Notifications.** An alert when the nightly run ends, under section 2's rule; a weekly
summary every Monday, with last week's forecast against what happened. Both land in the
in-app inbox and a recorded outbox, which scripted customers "read"; nothing goes by SMS,
email or push. Sign-in codes go to outbox rows that no page shows (section 9). Wording:
never "you will"; no advice beyond the computed options; no mention of loans or advances.

## 5. Architecture
**Folders**, all new (layout from [decision 0001](../decisions/0001-repository-layout.md);
`services/simulator/` is not in it, hence decision 6):

| Folder | Job in Stage B |
|---|---|
| `services/api/` | FastAPI app: sign-in, pages, link flow, webhook receiver, mock plan, ops view |
| `services/pipeline/` | Sync worker; nightly job (features, forecasts, alerts, messages); outcome scoring; weekly training; replay and gate jobs |
| `services/simulator/` | The outside world: the synthetic bank, scripted customers, clocks, fault switches |
| `ml/src/shortfall_ml/sim/`, `ml/configs/sim/` | The generator stepped a day at a time, scenarios, truth tables, the oracle. Stage C extends them |
| `ml/src/shortfall_ml/`: `features/`, `models/`, `coldstart/`, `actions/`, `explain/` | Feature functions; classifier and forecaster; stage rule and priors; computed options; facts object, prompt and figure check |
| `infra/` | Database roles and grants, backup and restore scripts, the secrets checklist. Railway's config stays in `.railway/railway.ts` (decision 0002) |

**Data flow**

```
ml/sim world, one day at a time ---> truth tables: evaluation jobs only
 -> synthetic bank (services/simulator) --signed webhook--> services/api
 -> sync worker (services/pipeline), by cursor, insert only -> Postgres event store
 -> nightly: features_daily -> simulation and models -> forecasts, alerts
 -> facts + options -> LLM text -> figure check -> messages -> inbox, recorded outbox
 -> scripted customers open, tap, act: the world's next days change
 -> alert_outcomes -> weekly training -> registry -> your release review
```

**Three rules of the design**

1. The pipeline sees only what an aggregator would send. Evaluation jobs alone read truth,
   through their own database role; a CI test fails if pipeline or modelling code imports
   the truth loader (Stage C's plan sets the same rule).
2. One `AggregatorClient` interface (link, exchange token, sync, balances, remove), with the
   synthetic aggregator its only full implementation. A webhook is a hint: the worker
   fetches the data itself (threat B4).
3. The live cohort runs on Railway on the real date. Replay and gate runs use the same image
   on other machines, each with its own Postgres, on a fast clock.

**Vendors**

| Need | Choice (proposal) | Why | Fallback |
|---|---|---|---|
| Bank data | Our own synthetic aggregator. It copies one vendor's shapes, meaning field names and call flow only, from its public documents (decision 4; recommended: Plaid). No vendor text, sample data, SDK code, logo or name goes into the app | No real accounts exist; we control the scenarios and know the truth | That vendor's sandbox, for a contract test only (step X2) |
| Hosting | Railway, a project separate from the demo (decision 7) | The demo's image, cron and secret handling carry over | Any container host: the image is a plain Dockerfile |
| LLM | Not chosen (decision 8) | — | The Stage A template: the app works with no LLM (section 2) |
| Sign-in | Built in `services/api` (decision 5) | Scripts must sign in hundreds of customers; attack tests need full control | A hosted sign-in service in test mode (threat B3) |

No payment, SMS, push or email vendor is used. LightGBM and SHAP (memo) and scikit-learn
are new in `ml/pyproject.toml`.

**Reused** from the demo ([demo-on-railway.md](demo-on-railway.md)): `jobs.refresh` as the
nightly job's baseline path (step 13); `jobs.compute_metrics` as the weekly release report;
the tables `forecasts`, `alerts` and `recurring`, with user id and versions added; `web/app.py`,
the chart, the Dockerfile and the `.railway/railway.ts` pattern; `LoginLimiter`, with its
limits held in Postgres. From Stage A: its gate report, one-command gate and export
writers.

## 6. Data
**Sources.** All synthetic: the generator through the synthetic aggregator, scripted
customers' actions, and what the system computes.

**Schema** (all new; money as exact decimals):

| Group | Tables | Notes |
|---|---|---|
| People and access | `users` (role, cohort, dataset id), `sessions`, `login_attempts`, `login_codes`, `access_log` | Every customer row has a dataset id, by database constraint; only the simulator's scripts create one (compliance B6). Viewers and the owner: a handle and a password hash (compliance B10). `login_codes` holds hashes only. No email, phone or card field |
| Linked accounts | `aggregator_items` (encrypted access token, sync cursor, status), `accounts` | One account per customer |
| Event store, append-only | `raw_webhooks`, `transaction_events`, `balance_snapshots` | Per event: the aggregator's transaction id; type (added, changed, removed); posted date; amount; description; pending flag; payment type and originator (requirement G8); `first_seen_at`. Insert and select only (platform B1) |
| Computed nightly | `recurring`, `merchant_map`, `features_daily`, `forecasts`, `alerts`, `options`, `messages`, `notifications` | `features_daily`: one row per user per day, with feature-set version, cold-start stage, days of history and a `backfilled` flag. Forecasts, alerts and messages carry the model version |
| Feedback and ML platform | `alert_outcomes`, `user_corrections`, `subscriptions` (mock); `model_registry`, `model_metrics`, `drift_checks`, `job_runs` | Registry fields: platform B4 |
| Simulator: schema `sim`, own role | `sim_users` (income type, settings, scenario, seed, generator version), `sim_truth_daily` (true balance; what happens with no alert), `sim_actions` | The pipeline's role has no rights here (section 5, rule 1) |

**Rules.** Features, labels and backfill follow platform B1–B2's six rules (requirements
M3, M4); training reads `features_daily`, the log of what was served. History at link, per
customer: none (20%), 30–59 days (20%), 60–180 days (60%). It is backfilled and earns no
user-months; the first group supplies the cold-start rows.

**Labels**

| Label | How it is collected | Known when | Used for |
|---|---|---|---|
| Balance per day ahead; shortfall within 7 and 14 days | Nightly join of `forecasts` to the event store | D+7, D+14 | Error and range checks; classifier training and scoring |
| Alert opened; the tap; action seen; shortfall avoided | `notifications`, the app and the outcome job. "Avoided" is true when `sim_truth_daily` shows a shortfall with no alert (requirement G6) | Same day to D+7 | The feedback loop (7.9); a later recommendations model (memo) |
| Corrections to bills and pay; stated and true income type | The app; sign-up; the simulator | When made | Scoring the detector and the segment rule (platform B7) |

**Counted synthetic user-month** (row 11): 30.4 user-days on which the pipeline took that
user's events in through the aggregator interface, wrote that day's features and forecast on
the real or fast clock, and the account reconciled. Gate sets do not count. Live cohort:
300 customers linked over days 28–34, then 3 new a day, on the real date: about 640
user-months by day 84 (estimate). Replay cohort: 2,000 customers × 12 simulated months:
about 24,000, or 730,000 user-days.

Estimates. Seed 42 has 0.31 shortfalls per account per month (906 in 500 accounts × 180
days), so the replay should hold about 7,300; it is doubled until the open-set headline
moves by under 1 point (platform S18). Salaried accounts go short least: 0.0235 times per
account per month on seed 42 (6 shortfalls), 0.068 on eight more seeds (150; scratch run).
At the lower rate, 400 salaried shortfalls need about 1,400 accounts for 12 months.

**Gate job size**

| Part | Cells | User-days (estimate) |
|---|---|---|
| Standard users by income type (rows 1 and 4–6) | 5 | 0.7 million; salaried alone 511,000 |
| Open hard sets (row 2) | 9 | 1.1 million: 98,000 to 149,000 a cell (counts in the Stage A plan, 7.3) |
| Sealed pack (row 2) | 4 | 0.5 million |
| Cold start (row 3) | 1 | 0.1 million |
| Sensitivity on the candidate (7.2, check 6) | 6 runs × 3 pooled sets | 1.3 million |
| Total | | 3.7 million |

Row 1 is read on the default income mix; users added to fill one income type count only in
that type's cell. Run time, the time limit and the fallbacks: sections 11 and 12.

**Retention and deletion**

- Everything can be rebuilt from generator version, settings and seed, so retention is about
  cost and what Stage C needs. Kept for the project's life: event store, `features_daily`,
  labels, registry, messages. Raw webhooks and logs: 30 days. Backups: daily, kept 14 days
  (proposals; the host's options are open).
- Disconnect and delete: the token is revoked at the synthetic bank, the customer's rows
  are removed and a deletion record is written, the one exception to append-only (platform
  B1–B2, rule 6).
- Nothing real enters git or the database. `scripts/check_no_data.py` stays on.

## 7. AI/ML
### 7.1 The baseline today
The baseline for every model is the Stage A simulation on `main` (`db47bf4`). Fix 1 (PR #4)
and its follow-up (PR #5) were merged on 2026-12-08. The follow-up scores no forecast dated
before an account opens, draws history from open days only and pools over a separate
reference population. Alerts use the shared threshold you chose, 0.10 (`DEFAULT_THRESHOLD`
in `risk/shortfall.py`). The other two fixes in `ml-hard-scenarios.md`, a cold-start
fallback and a low-cushion warning, are this stage's work (rows 3 and 2).

Sources. F: [ml-forecast-followup.md](ml-forecast-followup.md), the standard set (seed 42)
and a 500-account hard run. A: the Stage A plan, 7.3 and 7.4, eight development sets of 500
accounts on the hard config. Both use the reference pool, the 0.10 threshold and weekly
scoring.

| Measure | Today | Source |
|---|---|---|
| Standard accounts | 93% caught at 0.38 false alarms per user per month; worst income type, gig, 0.51; mean error $292. At 0.05: 95% at 0.74, with hourly accounts at 1.00, the limit | F |
| Range (P10–P90) | Holds the real balance 82% of the time on standard accounts (71% before fix 1). Hard sets: 74% in F, 73% in A | F, A |
| Expense clusters | 41.5% caught (400 shortfalls; 95% interval 37–46%); range 30% | A |
| Cold start | 41.3% caught (189 shortfalls; 34–48%); range 35%. By days of history: 31% with 1–14, 50% with 15–21, 68% with 22–28. At 0.05: 53% in F on 15 shortfalls, 62% in A, with hourly accounts at or over the limit | A, F |
| Other hard cells | Seasonal 62.8%, tipped 77.6%, job loss 79.8% (range 40%); the other five scenarios 83–87% | A |
| By income type | Salaried 79.2% to freelance 90.7%: lowest ÷ highest 0.87 | A |
| Stated chance | Up to 17 points too high: shown 76%, happened 59%. 7 of the 9 tenths above 10% are off by more than 10 points | A |

Cautions. F's cold-start figure rests on 15 shortfalls, so every gated cell needs 400.
Runs differ: cold start reads 41.3% here, 45.8% in A's 12,000-account batch and 45% in the
platform plan's run; hence the bootstrap over users. The simulation works much as the
generator does (a schedule plus random spending), which flatters it, and 0.10 was chosen on
the seeds it is reported on (platform A2). Scored daily, seed 42 reads 96% caught at 0.66
false alarms (scratch run; step 13 re-measures), so thresholds are set at 0.5.

### 7.2 The generator, the test sets and realism
| Part | Today | `gen-v2` adds |
|---|---|---|
| Time | 180 days per account, made in one pass; all open on 2026-06-01 | One day at a time, with saved state, reacting to alerts (7.9). Staggered opening dates. 12-month runs, so the seasonal curve is seen whole |
| Delivery | Finished rows in files | Pending then posted; corrected, removed, duplicate and late rows; a 3-day gap (platform plan, Stage B additions) |
| Deposits | A description only | Payment type and originator (requirement G8; platform S4). Proposal (decision 11): employer payroll and weekly gig payouts are typed payroll, with an originator id; gig instant cash-outs, instant transfer; freelance client payments, web or P2P with the client as originator; cash deposits, neither |

Acceptance for the stepped world (decision 17): with scenarios and reactions off, it
reproduces `synth.py` for seed 42 exactly (platform S3). The reaction rules (7.9) are
versioned apart from `gen-v2`.

**Names. Rule: no bank's name in a description.** Today the generator names two car lenders
that are banks (`synth.py`, `_bills()`, about line 268) and a bank-owned payment network, in
half of freelance payments and one of three rent descriptions (about lines 184 and 250).
Step 15 replaces them with made-up names before the freeze, unless Stage A has done so
(compliance plan, decision 1). A CI check generates 1,000 accounts and fails on any name
from a deny-list of banks and bank-owned networks. Decision 16, on day 14, settles the
rest: the three pay-later providers in `bnpl` (`scenarios.py`, about line 140), one of
which may hold a bank licence (compliance plan); the car-finance name in `new_bill`; the
payment processor in freelance descriptions; and other merchants' real names (compliance
A6). Recommended: replace every lender and payment firm.

**Test sets**

| Set | Seen during model work? | Used for |
|---|---|---|
| Training world: 5 income types and the 8 scenarios, training and tuning seeds | Yes | Training on one set of seeds; thresholds, calibration and settings on another (platform S15, rule 2) |
| Open hard sets: the 8 scenarios, `tipped` and `seasonal`, other seeds; leave-one-scenario-out and out-of-range runs (platform S15, levels 4 and 5) | Yes. The two income types are never used for training, tuning, features or priors | The weekly release report. Reported, not gated |
| Gate sets: new seeds for all of the above, picked by you on day 77 | No | Rows 1–6 |
| Sealed pack: 2 income types and 2 scenarios, on their own branch | Only by its author and you | Row 2 |

**Sealed pack: rules of the game.** A proposal until you confirm decision 12 on day 21, and
public from then; the author starts after that. New income types are built from the parts
the existing seven use (payroll, platform payouts, client payments, cash deposits, calendar
effects). New scenarios change income, bills or expenses by no more than 1.5 × the size or
length of the existing eight. Nothing changes how balances or fees work, so the pack is
settings on top of `gen-v2` and the oracle runs it unchanged. A set that fails the
consistency checks is fixed by its author before scoring, and the fix is recorded.

**Realism checks.** Checks 1–5 must pass before the day-21 freeze, and again for any new
version.

| # | Check | Passes when |
|---|---|---|
| 1 | Internal consistency | Balances equal the opening balance plus flows, to the cent. Pay follows each income type's rhythm |
| 2 | Public statistics | 5 to 10 published figures about irregular earners, each with a source and a range; the generator lands inside each range, or the gap is written down (decision 10) |
| 3 | Aggregator shapes | Every synthetic webhook and sync reply matches the chosen vendor's documented field names and call flow. Step X2 runs the same pipeline against its sandbox |
| 4 | Importer round trip | Stage A's export writers and round-trip test (its T5a) rerun on `gen-v2` data: all 7 layouts import back to the same transactions, to the cent |
| 5 | Eye test | You read 20 sampled statements, 4 per income type, and mark what a real statement would not show. Each mark becomes an issue. Passes with at most 2 of the 20 marked (platform S16) |
| 6 | Sensitivity | Rows 1–6 are re-run with each main setting moved 25% either way: spending level, expense-shock rate, pay variation. Twice: before the freeze on the baseline, the naive forecast and the oracle (open seeds); at the gate on the frozen candidate, on three pooled sets (standard, hard, cold start) of 400 shortfalls each. A result that flips is flagged in the gate report; it gates nothing |

Two known tells are fixed before the freeze (platform S16): expense clusters use 4
descriptions found nowhere else, and a replacement job pays on its own weekdays from its own
employers.

### 7.3 Features
The memo's features, per user per day, built point in time: platform B2 holds the list. No
feature is a merchant or employer name (platform S16). Stage B adds:

- **The simulation's output:** its 7- and 14-day chance, low point and days to it, so
  trained models start from the baseline.
- **Scheduled flows:** bills due and pay expected in the next 7 and 14 days.
- **History and freshness:** days of history, cold-start stage, days since the last sync,
  `backfilled`.
- **Sign-up answer, segment and priors:** the stated income type, platform B7's segment
  and the priors of 7.6.

### 7.4 Shortfall classifier
- **Purpose and inputs:** the chance that the balance goes below $0 within 7 days (drives
  alerts) and within 14 days (shown in the app), from each user's daily row in
  `features_daily`.
- **Method:** LightGBM, one model per horizon, trained across all users (memo). Natural class
  balance, no synthetic oversampling (requirement M2). Isotonic calibration, fitted on a
  later period than training, one curve per cold-start stage (platform B5).
- **Reasons:** an alert's top 3 reasons come from SHAP once a trained classifier is live.
  While the simulation is live they come from its schedule, as in today's template
  (`messages/weekly.py`): the largest bills due before the low point, and the days to the
  next expected pay.
- **Baseline it must beat:** the simulation's chance on the same users and days, raw and
  after the same calibration step.
- **Metrics and targets:** requirement M1's: share caught at the false-alarm limit, PR-AUC,
  calibration error; never accuracy or ROC-AUC. To go live (platform B3): more shortfalls
  caught than the calibrated simulation at the same false-alarm rate, by more than the 95%
  interval; a lower Brier score;
  row 4's limits; no income type or cold-start stage more than 5 points below the live
  model (platform B7).
- **Evaluation design:** train on earlier days, test on later ones; a second test on
  held-out users (5 folds, grouped by user); the open hard sets every week; the gate job
  once. Tables by income type, cold-start stage, history band and scenario.
- **How it fails safely:** the simulation stays live until a candidate passes, and takes
  over again on one config change. No alert when the last sync is over 48 hours old: the app
  says the data is stale. A night's alerts are held above 3 × the 14-day average.

### 7.5 Balance forecaster
- **Purpose and inputs:** P10, P50 and P90 of the end-of-day balance for each of the next
  14 days (the chart, the low point, the dollar gap in messages), from `features_daily` and
  the scheduled bills and pay. Stage C's cap leans on the bad case.
- **Method:** option A (proposal): quantile gradient-boosted trees (LightGBM) predict the
  balance change the schedule does not explain, for days 1–14, at the 10th, 50th and 90th
  percentiles. Scheduled flows are added back; crossed percentiles are sorted. One factor
  fitted on later data widens the range (platform B5), more before cold-start stage 2.
  Option B, only if A misses: a pooled time-series model (memo).
- **Baseline it must beat:** the simulation with fix 1: $292 mean error and 82% inside the
  range on standard accounts; 73% on the hard sets (7.1). Where ETS has the lower error
  today, after a job loss ($631 against $681) and on cold-start accounts ($717 against
  $806; the Stage A plan, 7.3), ETS is the bar.
- **Metrics and targets:** row 5's limits and its pinball loss. Mean error below the
  baseline's, overall and for every income type.
- **Evaluation design:** as for the classifier.
- **How it fails safely:** the simulation's range stays live until a candidate passes. When
  the classifier alerts but the P10 path stays at or above $0, the message uses the
  template's "money looks tight" wording and names no dollar gap.

### 7.6 Cold start in three stages
Requirements C1 and C2 replace the memo's single rule (pooled model until 30 days of history)
with three stages (platform B11).

| Cold-start stage | Starts when | The forecast uses |
|---|---|---|
| 0 | The account is linked; no pay deposit seen | Balance and spending so far; the stated income type; priors from similar synthetic accounts for pay size and rhythm, bill load and the largest bill's day |
| 1 | The first pay deposit is seen | The above, with the customer's own pay amount and day. Priors still supply the rhythm and bills not yet seen twice |
| 2 | Two or more pay deposits, rhythm confirmed | The customer's own schedule and the main models. Priors off |

- **Pay deposit:** a credit typed payroll, with an originator (requirement G8; typing in
  7.2). A gig cash-out is not one.
- **Rhythm confirmed:** pay deposits in a row from one originator, with gaps inside the
  detector's windows (`recurring/detect.py`): three deposits 7 ± 1 days apart, or two 14 ± 2
  or 30 ± 4 days apart. Weekly needs three: a gig account cashes out on about 1 day in 4,
  so two cash-outs often fall 6 to 8 days apart.
- **Income with no rhythm.** Freelance accounts have no recurring pay stream in the
  generator (`_freelance_income`), so they would never leave stage 0. Proposal (decision
  11): for an account that states freelance income, a client payment counts as a pay
  deposit, and stage 2 starts with two or more and 30 days of history.
- **The sign-up answer.** Held-out and sealed income types answer "other". So do 10% of
  training-world customers (proposal), so the answer is not new to the models.
- **Similar accounts (requirement C2):** the 20 nearest (proposal) training-world accounts
  in stage 2 with 90 or more days of history: never the accounts being scored, never a
  held-out income type (platform S15, rule 5). Nearness uses only what a new account can
  show: stated income type, balance, spending per day and, in stage 1, the first pay amount
  and weekday.
- **Two uses.** The priors are features for the pooled models, and they give the simulation
  a provisional pay stream and rent bill (fix 2 in `ml-hard-scenarios.md`). Step 14 builds
  both early, so day 21 shows what priors alone do for row 3.

The model for accounts before cold-start stage 2:

- **Method:** pooled model plus nearest-peer priors (memo), with each stage's own priors,
  calibration curve and threshold.
- **Baseline it must beat:** the simulation with fix 1 on cold-start accounts: 41.3% caught
  at the shared threshold (7.1); ETS for error there ($717); and the pooled model without
  priors.
- **Metrics and targets:** row 3, and row 5's 75% for the range. Each stage is reported
  alone, with counts; under 100 shortfalls reads "too few to judge".
- **Evaluation design:** held-out accounts that open on staggered dates, scored from their
  first day. Rows by cold-start stage and days since opening (platform B7). Drift is checked
  by stage (requirement O4).
- **How it fails safely:** "Early estimate" on every screen and message before stage 2; a
  wider range; with fewer than 20 peers, the pooled model without priors.

### 7.7 Computed options and the cushion line
Not models. Code reruns the forecast with one change, so every option is a computed fact
(platform B8, step 1).

- **Options:** move one bill of $50 or more (the template's `min_bill`) to the day after the
  next expected pay; or hold back a stated amount of everyday spending until that pay. Shown
  only if the rerun brings the 7-day chance under the alert threshold.
- **Cushion line** (`ml-hard-scenarios.md`, "Next"): "A surprise bill of $X or more would
  take you below $0", where X is the lowest P10 balance in the next 14 days. Shown when X
  is under $200, the generator's smallest expense shock (proposal). Not an alert, and in no
  metric.
- **Check:** on the simulator's truth, at least 70% of offered options avoid the shortfall
  when followed (proposal). Below that, options are not shown.

### 7.8 LLM text
- **Purpose:** turn computed facts into a short message and one coaching line. It explains;
  it never decides (memo).
- **Inputs:** one customer's facts object: the chance, low points, dates, upcoming bills and
  pay, the top 3 reasons, any option with its computed effect. Computed values and merchant
  names only (compliance B4; threats B6, B7).
- **Method:** as platform B8: facts, LLM text, a figure check in code on every message, the
  template on failure. One tightening: the LLM writes named slots ("{gap}", "{date}"), code
  fills them, and the check also rejects any digit or number word outside a slot.
- **Baseline it must beat:** the Stage A template message.
- **Metrics and targets:** row 7. At most 60 words per notification (proposal). The working
  alarm is platform B8's: more than 1% fallbacks in a week.
- **Evaluation design:** the suite: 50 cases at the first LLM message (platform B8), 200 by
  day 70 (5 income types × 8 situations × 5 variations), each run 3 times, some with
  merchant names that carry instructions. You read 20 outputs for tone before each prompt
  release. Then 14 days in shadow.
- **How it fails safely:** one retry, then the template. One switch returns everyone to
  templates. Daily caps on calls (section 9).

Merchant names, the memo's second LLM use, are step X1.

### 7.9 Feedback loop
- **Three rules** for the memo's feedback labels, against platform B9's trap: an alert that
  works looks like a false alarm. Accuracy is scored on passive runs (section 2). Training
  leaves "alerted and acted" rows out of the "no shortfall" class. The simulator records
  what happens with no alert (requirement G6), so no hold-out group without alerts is
  proposed (decision 15).
- **Checks** (proposals): the pipeline's "avoided" label agrees with the truth on at least
  90% of acted-on alerts. A model retrained weekly on the live cohort, reactions on, loses no
  more than 2 points of share caught on the open sets against one trained on passive data.
- **Reaction rules** (assumptions; base value, then the range across customers): 70% open an
  alert (40–90%); 50% of those act when an option is offered (20–80%); 60% tap a response
  after acting (30–90%).

### 7.10 MLOps essentials
Registry, weekly retraining, monitoring and segment review run as platform B3–B7 and
requirements section 6 specify. Stage B's own choices:

- **Releases:** a candidate goes live only under platform B3's four conditions and section
  8's release checks, and you approve it (decision 14).
- **Monitoring:** scoring is nightly, so the "hours" cadence runs with each nightly run.
  Row 8e's drift drill switches a scenario from 7.2 on for 30% of live customers on a date
  the pipeline is not told; the monitor must flag it within 7 days.
- **Segments:** the segment rule must be right for at least 90% of synthetic accounts
  (proposal).

**Rollout ladder** (requirement O7; proposal). Shadow, then 1%, 10% and 100% of live
customers by user-id hash, gated on nightly run time, change in alert rate and fallback rate:

| Step | Shortest stay | Moves up when |
|---|---|---|
| Shadow: scored and stored, not shown | 7 nights | Every night ran on time. On matured live labels the candidate catches no fewer than the live model (with under 100 shortfalls there, the open-set report stands). Alerts per user are 0.5 to 2 × the live model's |
| 1%: 3 of 300 customers | 2 nights | Both nights on time, with 0 errors |
| 10% | 3 nights | Nightly run within row 9's 10 minutes. Alerts per user 0.5 to 2 × the shadow figure. The simulation stood in for the model on 5% of forecasts or fewer |
| 100% | Until the next release | The weekly segment review |

The ladder takes at least 12 nights, so a release approved by day 65 reaches 100% before
the freeze.

## 8. Compliance and legal
Decision 0003 limits compliance to what a synthetic system needs. The detail is in
`cross-compliance.md` (its parts B1 and B3 are retired); row 10e needs every Stage B row of
its obligations table closed. No lawyer review is planned.

| Rule (decision 0003) | What Stage B does | Who checks, when | Blocked until then |
|---|---|---|---|
| Clear labelling (compliance A1, A2) | The banner on every page; a "what this is" page; every message ends "Demo: made-up data". A CI test fails on any route without the banner. Platform S17's sentence, with the dataset id, on the ops view and in every release report, model card and gate report | You approve the wording by day 28. CI on every PR. Me, at each release | The first deploy; showing any number outside the repo |
| Never imitate a real bank or brand (compliance A6, B9) | Made-up bank names on every screen; no logos or copied designs. No bank's name in a generated description (7.2); other real names stay as plain text until decision 16 | CI. You, with decision 16 on day 14 | The `gen-v2` freeze; the first deploy; a public domain |
| No real personal data; nothing sent out (compliance A4, A5, B6, B7, B8, B10) | Scripts create every customer, with a dataset id; a row without one takes the app offline (step 21). Viewers get a handle and a password; logs are kept 30 days. A test walks every form for card, email, phone and address fields. Notifications and sign-in codes are inbox and outbox rows; a test fails if an email, SMS or push library is installed | CI. The reviewing agent (step 36). You, for each outside source (decision 10) | Loading the live cohort; inviting a viewer; any notification feature |
| Vendor terms (compliance A8, B2, B5) | One page per vendor in `docs/compliance/vendors.md`: the aggregator whose shapes we copy, for its developer-documentation terms (may field names and call flow be copied into a mock?); the host; the LLM provider; a sandbox, if used. Agents never click through terms | Me drafts, you accept: the aggregator's page by day 1 (step 2), each other page before that vendor's first key | Step 7; the deploy; the first LLM call; the first sandbox call |
| LLM prompts and text (compliance B4) | Computed values and merchant names only. No decision, limit or decline reason in LLM text (row 7a) | The suite, on every prompt version | Any LLM call from a deployed service |
| Model-risk methods (the model-risk table in `cross-compliance.md`, tiers 2 and 3) | Release checks: a report and a model card (`ml/model_cards/`) per release; an agent that did not build the model reruns the evaluation from the dataset id. Then 7.10's rollout ladder; for LLM text, the suite and 14 days in shadow | The validating agent, then you, at each release | A model going live |

## 9. Security and fraud
The controls are the rows of `cross-fraud-and-risk.md`; its threats A1–A11 carry over. No
money is held or moved, so fraud means data only (memo). The table gives each Stage B
threat an injected test and a step; a blank cell means the fraud plan's control is used as
written. Row 10a needs every test to pass.

**Keys and tokens.** No agent holds a deploy token or a vendor key (threat A8), and no CI
job holds a paid key: jobs that need the LLM key run on the host. CI holds one deploy key
(threats A1 and A2): while the repository variable `RAILWAY_IAC_ENABLED` is "true",
`.github/workflows/railway-config.yml` reads the repository secret `RAILWAY_TOKEN`, and its
plan job runs on a pull request, before your review. So Stage B's project gets its own
token (decision 7), and step 20 leaves the variable off, with config applied by hand, or
puts the secret behind an approval only you can give (section 12).

| Threat (B1 is FR-B1) | Stage B adds to the fraud plan's control | Injected test (row 10a) | Step |
|---|---|---|---|
| B1: an aggregator token is stolen | | A database dump holds no readable token. A revoked token fails at the synthetic bank. Customer A's token cannot fetch customer B | 11 |
| B2: the database or a backup leaks | The host's disk encryption is to confirm | The pipeline cannot read schema `sim`; the app cannot update events. One restore from backup | 10, 20 |
| B3: account takeover | Customers: a one-time code. Viewers: a password. The owner: a password and an authenticator code (proposal). 5 failures per 300 seconds per account and per address. Codes last 10 minutes and work once. 12-hour sessions | 10,000 guessed sign-ins across 300 accounts open 0. A cookie reused after sign-out is refused. Forged form posts are refused | 17 |
| B16: a sign-in code is read from the outbox | Codes are stored hashed (`login_codes`). The one readable copy is an outbox row that only the simulator's service role reads, over its keyed internal route (B14); it is erased when read, or after 10 minutes. No page or log shows a code | Across every route, a viewer or another customer reads 0 codes | 12, 17 |
| B4: a forged webhook | | 1,000 unsigned, wrongly signed, replayed or stale webhooks write 0 rows | 11 |
| B5 (folded into A1): a secret leaks | A guard pattern per new key | The guard and a CI scan find 0 | 20, 31 |
| B6, B7: text steers the LLM; too much is sent | | 20 instruction-like merchant names change 0 figures and 0 messages. Markup in a name or in LLM text is shown as text (threat A10) | 31 |
| B8: data in logs | | The CI log scan finds 0 tokens, sign-in codes or account-like numbers | 35 |
| B9: stolen cards pay for plans | | The form test finds no card field (compliance B7) | 18 |
| B10: data leaks anyway | | A table-top run of the one-page plan before day 77 | 36 |
| B11: one user reads another's data | | For every route and id, customer A asking for customer B's data gets "not found". Every write by a viewer is refused | 17, 35 |
| B12: someone enters real data | | Start-up with a production host or key fails. Sign-up without the simulator's token is refused | 11, 17, 18 |
| B13: the LLM key is abused | The fraud plan's proposed caps (its decision 12) | Past a cap, calls stop and templates take over | 31 |
| B14: the simulator's controls are reached | | Calls without the service key are refused | 7 |
| B15: the public API is abused | The same decision's limits per session, per address and per page | A route outside the fraud plan's four refuses a request with no session. A burst over the limit is refused. A request over the page cap gets the cap | 17, 35 |

**Who reviews** (step 36). An agent that built none of sign-in, ingest or deploy (steps 17,
11 and 20) reviews against this table and reruns every injected test. Me fixes what it
finds. You read the result before the freeze on day 77.

## 10. Build steps
Owners: **me** is the lead agent, **agent** a coding sub-agent, **you** the founder. Sizes
are agent work: S up to half a day, M up to 2 days, L up to 4 days. A step that would run
longer is split before it starts.

| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | `stage-b/decisions`: record decisions 1–7 and 17 in `docs/decisions/`; write the confirmed gate numbers and any carried Stage A miss here | you decide, me writes | S | Stage A CONTINUE |
| 2 | `stage-b/vendor-pages` (compliance plan, step 5): the aggregator's page in `docs/compliance/vendors.md`, on its developer-documentation terms | me drafts, you accept by day 1 | S | decision 4 |
| 3 | `stage-b/sim-world`: the generator one day at a time, with saved state, in `ml/src/shortfall_ml/sim/`. Test: reproduces `synth.py` for seed 42 exactly | agent | L | decision 17 |
| 4 | `stage-b/sim-truth`: truth tables, the no-alert outcome, the oracle, the test that keeps truth out of modelling code | agent | M | 3 |
| 5 | `stage-b/skeleton`: the three services as packages on `shortfall_ml`; Alembic migrations; the `runtime` image; CI on Postgres 18 | agent | M | decision 6 |
| 6 | `stage-b/sim-calendar`: staggered opening dates; 12-month runs; payment type and originator; the no-bank-name rule and its CI check | agent | M | 3 |
| 7 | `stage-b/synthetic-bank`: accounts, link page, token exchange, sync by cursor, balances, signed webhooks, admin routes behind a service key. Serves `synth.py` rows by date until step 8 | agent | M | 2, 5 |
| 8 | `stage-b/bank-delivery`: pending then posted, corrections, removals, duplicates, late rows; fault switches; real and fast clocks; the switch to the stepped world | agent | M | 3, 7 |
| 9 | `stage-b/eval-harness`: Stage A's gate report for any forecast table, under section 2's rules, with calibration and segment tables. Baseline, ETS, naive and oracle numbers | me | M | 4, 6 |
| 10 | `stage-b/event-store`: event tables, insert-only role, as-of view, nightly reconciliation against the synthetic bank | agent | M | 5 |
| 11 | `stage-b/ingest`: `AggregatorClient`, webhook receiver, sync worker, token encryption, the no-production guard | agent | M | 8, 10 |
| 12 | `stage-b/outbox`: inbox and recorded outbox; code rows only the simulator's role can read; the test that no email, SMS or push library is installed | agent | S | 5 |
| 13 | `stage-b/nightly-baseline`: `jobs.refresh` on the event store: detection, the simulation with the reference pool, the alert rule at 0.10, the template message with computed reasons, a version on every row. Test: equals the batch harness on 100 users | agent | M | 9, 11, 12 |
| 14 | `stage-b/cold-start-rule`: the stage rule and peer priors (7.6); stage rows in step 9's report; the priors feed the simulation | agent | M | 9 |
| 15 | `stage-b/realism`: checks 1–5; the generator card; the no-tells check and its two fixes; the importer round trip, with compliance A3's renames; the name changes | agent | M | 6, 8; decisions 10 and 16 |
| 16 | `stage-b/gate-job`: the gate job and its report, on Stage A's one-command gate; the can-fail check; sensitivity on the baseline; tag `gen-v2` | me | M | 9, 14, 15; decision 11 |
| 17 | `stage-b/sign-in`: one-time codes, roles, limiter in Postgres, sessions, sign-in-again rule, `access_log`, the sign-up token, rate limits and page caps | agent | M | 12; decision 5 |
| 18 | `stage-b/web-app`: section 4's screens; banner test; form-walking test; marked-safe test | agent | L | 13, 17; decision 3 |
| 19 | `stage-b/scripted-customers`: scripts that sign up, link, open, tap and act; the dataset-id constraint; reaction rules; plan state changes | agent | M | 7, 18 |
| 20 | `stage-b/deploy`: services in Railway's config; the host's vendor page; secrets and the deploy-token guard; start-up refusals; backups and one restore; database roles in `infra/` | me; you create the project and set the secrets | M | 11, 18; decision 7 |
| 21 | `stage-b/provenance-stop` (compliance plan, step 6): a nightly count of customers without a dataset id; above 0 the app serves a maintenance page. A test plants one such row | agent | S | 19 |
| 22 | `stage-b/live-cohort`: 300 customers on the real date; nightly and weekly crons; `job_runs` | me | S | 19, 20, 21 |
| 23 | `stage-b/features`: the memo's feature groups and 7.3's; `features_daily`; the rebuild test in CI | agent | L | 13, 14 |
| 24 | `stage-b/replay`: the replay cohort on the fast clock; throughput on 100 users against row 9; a bulk loader, tested to write the same event rows; the user-month counter | agent | M | 16, 19, 23 |
| 25 | `stage-b/classifier`: LightGBM for 7 and 14 days, calibration, SHAP reasons; release report against the simulation, raw and calibrated | me | L | 23, 24 |
| 26 | `stage-b/forecaster`: percentile model, range factor, release report | agent | L | 23, 24 |
| 27 | `stage-b/cold-start-models`: per-stage calibration and thresholds; the pooled model with priors; report by stage | agent | M | 14, 25 |
| 28 | `stage-b/registry-and-retrain`: registry, weekly training job, release report and model card, the independent rerun, the rollout ladder, kill switch | me; an agent that built no model reruns | M | 25 |
| 29 | `stage-b/monitoring`: cadences, drift measures, integrity alerts, the alert-volume hold, playbooks, the drift drill | agent | M | 28 |
| 30 | `stage-b/options`: computed options and the cushion line; the 70% check | agent | M | 4, 13 |
| 31 | `stage-b/explain-shadow`: facts object, prompt, slots, figure check, the suite at 50 cases, fallback; LLM text in shadow once you accept the provider's vendor page. With no LLM: all of it against a stub | me | M | 20, 22, 28, 30; decision 8 |
| 32 | `stage-b/explain-live`: the suite at 200 cases; the call caps; LLM text shown after 14 days in shadow; SHAP reasons join the facts | me | M | 25, 31 |
| 33 | `stage-b/feedback`: outcome job, `alert_outcomes`, acted-on rows kept out of "no shortfall", 7.9's two checks | agent | M | 19, 28 |
| 34 | `stage-b/ops-view`: the owner's page, with the dataset-id count | agent | M | 21, 28, 29 |
| 35 | `stage-b/fault-and-attack-tests`: fault drills and section 9's tests, each ending in a reconciliation | agent | L | 22 |
| 36 | `stage-b/security-review`: review against section 9; every injected test rerun; the table-top run | an agent that built none of steps 11, 17 and 20; me fixes | M | 35 |
| 37 | `stage-b/sealed-pack`: 2 income types and 2 scenarios on their own branch; you check them against the rules of the game | an agent that writes no model code; you | M | 16; decision 12 |
| 38 | `stage-b/freeze-and-gate`: tag `stage-b-rc`; merge the sealed pack; run the gate job once; write `docs/memos/stage-b-gate-report.md` | me; you review on day 84 | M | all above |
| X1 | `stage-b/merchant-llm`: rules first, results cached, each new mapping approved by hand | agent | M | Only if the rules score under 90% on unseen spellings |
| X2 | `stage-b/sandbox-contract-test`, with the sandbox's vendor page | agent | M | Only if decision 4 says yes |
| X3 | `stage-b/second-generator`: models trained on `gen-v2` are scored on it; reported, not gated | an agent that did not write `gen-v2` | M | Only if decision 12 says yes |

Each step is one branch and one PR.

**Milestones** (day 0 is 2026-12-22; a second Stage A review on 2027-01-05 moves every date
by at least 14 days):

| Day | Date | Must be true |
|---|---|---|
| 14 | 2027-01-05 | Steps 2–13: the pipeline runs end to end on one machine, from the synthetic bank's webhook to an alert in the outbox |
| 21 | 2027-01-12 | Steps 14–16: baseline, naive and oracle numbers in; realism checks passed; the test can fail; `gen-v2` frozen |
| 28 | 2027-01-19 | Steps 17–22: the app is deployed and the live cohort starts. 56 nights remain |
| 42 | 2027-02-02 | Checkpoint: steps 23 and 24 done; the first classifier report exists. No live cohort by now: stop and re-plan with you |
| 56 | 2027-02-16 | Steps 25–31: the models through release review; the first weekly retrain has run; LLM text in shadow |
| 70 | 2027-03-02 | Steps 32–35: LLM text shown; the suite at 200 cases; fault and attack tests done |
| 77 | 2027-03-09 | Steps 36 and 37: security review closed; sealed pack ready; freeze |
| 84 | 2027-03-16 | Step 38: gate report and review |

**Spare time, at the size caps.** To day 14 the longest chain is 10 days (steps 3, 8, 11,
13): 4 spare. To day 21, 12 days (3, 4, 9, 14, 16): 9 spare; step 15 has 3 after decisions
10 and 16 arrive on day 14. To day 28, 17 days (the day-14 chain, then 18, 19, 21, 22): 11
spare.

**Reviews over the holidays** (decision 2). From 2026-12-24 to 2027-01-01 (days 2–10) a
reviewing agent that wrote none of the step's code reviews each PR within a day, and later
steps build on the reviewed branch. You merge the stack between 2027-01-02 and 2027-01-04.

**If late, cut in this order:** X3, X2, X1, the weekly summary, the 14-day classifier
(keep the simulation's 14-day chance, calibrated), the replay down to 1,000 users. Nothing on
the gate table is cut.

## 11. Costs

| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Hosting on Railway: api, sync worker, crons, simulator, Postgres, backups | — | Not known | Railway's price list and the first month's bill |
| LLM calls | Suite: 600 calls per prompt version (200 cases × 3) | About 1,600 to 2,300 messages (estimate: 300 to 450 live customers × (4.3 weekly summaries + up to 0.9 alerts)); price not known | Tokens per message measured on the suite, then the provider's price list. No call before decision 8 sets a ceiling |
| Replay and gate job compute | At row 9's speed (estimates): the replay's 730,000 user-days take about 61 hours on one worker; the gate job's 3.7 million (section 6) about 52 hours on 6 workers, twice if the retry is used. On your machine or a rented one; price not known | — | Step 24 measures the speed on 100 users; none is measured today. Section 12 |
| Aggregator sandbox (step X2); hosted sign-in (decision 5); coding agents' usage | Not known | Not known | Price lists; agents' usage is not measured today |
| Payments, SMS, push, email; model libraries; a lawyer | $0 | $0 | None used; open source; decision 0003 |
| Your time | PR reviews: about 13 to 19 hours (estimate: 38 PRs at 20 to 30 minutes each). The reviews on days 21 and 84 | About 3 hours a week (estimate): release approvals, tone reads, the eye test, decisions | Estimate |

## 12. Risks and open questions

| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| Models learn the generator, not the world | Every number here may flatter the system | Real data, which is out of scope. Bounded by held-out seeds and income types, the sealed pack, the sensitivity runs and, if chosen, a second generator | Every release report; day 84 |
| The two weakest cells may be beyond anyone: forecasts before cold-start stage 2, above all in stage 0 (41.3% caught today), and expense clusters (41.5%) | Row 3, or a cell of row 2, fails | The oracle sets each pass mark. Step 14 shows what priors do on open cold-start accounts; if short, two sign-up questions, next pay and largest bill (decision 11), or reset row 3 in writing. The cushion line is shown in the app, not sent as an alert (7.7) | Day 21 |
| The gate job or the replay is too slow; no pipeline speed is measured today | The gate report misses day 84; fewer user-months for row 11 | Step 24 measures 100 users against a floor of 3.3 user-days a second per worker (row 9). The gate job has 72 hours from day 77, plus 24 for second readings. If short, in order: more workers (cells are independent); the bulk loader in place of webhooks and sync; the review moves day for day. No cell is cut or read under 400 shortfalls | Day 35 (measured); day 77 (run) |
| The aggregator: do its documentation terms allow field names and call flow in a mock? Which fields does it send? A sandbox's terms and price? | Step 7 cannot start on that vendor; the event-store design; step X2 | Step 2's page. If the terms say no: the other vendor, then shapes of our own | Day 1 |
| Railway's price and limits: cron length, worker memory, private networking, backups, a second project from one repo's config. Can the deploy token sit behind your approval (section 9)? | Deploy design; rows 8 and 9; a token in reach of an unreviewed branch | Railway's documents and a trial run in step 20. If GitHub offers no approval-gated secret on this repo, `RAILWAY_IAC_ENABLED` stays off | Day 28 |
| The trained classifier may not beat the calibrated simulation on standard users | No trained classifier goes live there. The stage can still pass | Release reports. A finding, not a failure: platform B3 keeps the simulation live | Day 56 |
| Stage A's gate has not run, and a T2–T4 miss may be carried over. "Today" numbers are scored weekly, on development seeds | Gate in and the baseline may shift; rows 5 and 6 | Stage A's review. Steps 9 and 13 re-measure 7.1 on its tag, scored daily, with 400 shortfalls per cell | Day 0; day 21 |
| 38 steps in 84 days; one person approves; days 2–10 cross the year-end holidays | The gate slips | The reviewing agent and the merge by 2027-01-04; sizes re-estimated on day 14; the day-42 checkpoint; the cut list | Days 14 and 42 |

## 13. Decisions needed from you
Asked at the Stage A review, with CONTINUE: decisions 4, 6 and 17. By day 1 (2026-12-23),
before the holidays: decisions 1, 2, 3, 5 and 7. The rest by the day shown.

- [ ] **1.** Confirm the kill/continue table and the one-retry rule (section 2). Numbers may
  still change, in writing, until day 21.
- [ ] **2.** Day 0: the Stage A review on 2026-12-22 if it passes, else its second review on
  2027-01-05. PR reviews from 2026-12-24 to 2027-01-01: a reviewing agent, with you merging
  by 2027-01-04 (proposed), or other dates.
- [ ] **3.** Web first (recommended: it reuses the demo's pages, scripts drive it over HTTP,
  and all 11 gate rows can be measured on it), or a mobile app in `app/` (decision 0001).
- [ ] **4.** Whose shapes (field names and call flow only) the synthetic aggregator copies.
  Recommended: Plaid's: the memo names it first, and the data guard already blocks its
  secret pattern. You accept step 2's page on its developer-documentation terms by day 1;
  if they forbid it, MX is next. Also: a contract test against its sandbox (step X2), yes
  or no.
- [ ] **5.** Sign-in: build a small one in `services/api` (recommended), or buy a hosted
  service in test mode. With it, the fraud plan's limits (its decision 12) and the
  compliance plan's rules for viewer accounts (its decision 13).
- [ ] **6.** The new folder `services/simulator/`: amend decision 0001, or record it in
  Stage B's own decision record.
- [ ] **7.** Hosting: Railway, in a project separate from the demo, with its own token. The
  demo after Stage B is deployed: keep both (decision 0002's plan), or retire
  `services/demo` after the gate.
- [ ] **8.** LLM: the provider and model, whose price, speed, limits and terms are not
  known (the platform plan's decision 12); whether an outside LLM API is allowed under
  requirements section 7 (the compliance plan's decision 14). The ceilings are decided
  (2026-12-09, the fraud plan's decision 12): 1,000 calls a day from the message job, 1,000
  from suite runs, 8,000 a month. Day 35. No answer means the no-LLM branch (section 2).
- [ ] **9.** Cohort sizes and the user-month rule: 300 live, 2,000 × 12 months in the replay
  (section 6). Day 14.
- [ ] **10.** Realism targets: the public statistics, their sources and ranges. Day 14.
- [ ] **11.** Cold start: how `gen-v2` types deposits, cash-outs included (7.2); three
  deposits for a weekly rhythm; the rule for income with no rhythm; "other" at sign-up;
  whether sign-up may ask for next pay and largest bill if priors fall short. Day 14.
- [ ] **12.** The sealed pack: its author, the rules of the game, and a second generator
  (step X3), yes or no. Day 21.
- [ ] **13.** The proposed limits, as one list: the gate table and its nine rules;
  thresholds at 0.5 false alarms; 20 peers; options at 70%; 7.9's checks and reaction
  rules; the rollout ladder; the gate job's 72 hours. Day 21.
- [ ] **14.** Who approves model releases and prompt versions. Proposed: you, each one (the
  platform plan's decision 13). Day 42.
- [ ] **15.** No hold-out group without alerts: the simulator's no-alert outcome replaces
  it. Day 42.
- [ ] **16.** Names in generated descriptions (7.2). No bank's name is a rule, not a choice.
  To decide: lenders and payment firms that are not banks (recommended: replace them), and
  whether other merchants keep real names (the compliance plan's decision 1). Day 14,
  before the freeze.
- [ ] **17.** Who builds the day-at-a-time world: Stage B (proposed), with Stage C's step 2
  starting from it.
