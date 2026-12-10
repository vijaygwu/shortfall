# Plan: ML platform across all stages

Date: 2026-12-08 · Status: draft

Every user is synthetic, permanently
([decision 0003](../decisions/0003-synthetic-users-only.md)). So the core of the ML platform
is the synthetic data platform: one generator and a set of simulators that supply all data,
all labels and every test set. This file says what each piece must do at each stage, the
simplest version that works, and what triggers an upgrade.

- **Ids.** Parts of this file start with `ML-`. Bare ids (G1–G8, M1–M4, U1–U17, C1–C2,
  R1–R8, O1–O8) are requirements in [requirements-risk-ml.md](requirements-risk-ml.md). This
  file carries its sections 1 (G), 2 (M) and 6 (O), and the evaluation outputs of 3a (U8–U17).
  The Stage B plan writes "platform B5" for ML-B5 and "platform S15" for ML-S15. An id keeps
  its number once a stage plan cites it.
- **Owners.** *You* is the founder, *me* is the assistant leading the build, *agent* is a
  coding sub-agent.
- **Numbers.** "Proposed" marks a number for you to confirm. "Estimate" marks a guess.
- **Today** means `main` at commit `db47bf4` (2026-12-08). Fix 1, the wider forecast range,
  is merged and on by default. One alert threshold, 0.10, is shared by `run.py`, the demo
  and the reports. Section, step and decision numbers of the stage plans are as read on
  that date. Where one has moved, the stage plan wins.

## Goal

Any model in any stage can be trained, evaluated, released and monitored from generated data
alone, and any gate number can be rebuilt exactly.

It worked if **100% of gate numbers are rebuilt to the last digit** from three things: a code
commit, a dataset id (ML-S13) and a model version. "Reproducibility" below says how, and on
which machine.

## Gates: what turns each part on

| Stage | Gate that turns it on ([README.md](README.md)) | Parts turned on |
|---|---|---|
| A: synthetic pilot, weekly forecasts on held-out synthetic personas | None. Kill/continue review on 2026-12-22 | ML-S1, ML-S2, ML-S13 to ML-S18; ML-A1 to ML-A6 |
| B: app with synthetic linked accounts | A's synthetic gates: at least 60% of shortfalls caught 7 days ahead, at most 1 false alarm per user per month | ML-S3, and the first forms of ML-S4 and ML-S6; ML-B1 to ML-B11; M2, M3, M4, U11; O1 to O4, O7 and O8 in their nightly form |
| C: simulated small cash advances | B's synthetic gates and 1,000+ synthetic user-months | ML-S4 to ML-S10 in full; ML-C1 to ML-C8; M1, U8 to U17; O5, O6 |
| D: account and debit card, mock-first (vendor sandboxes at most) | C: simulated advance economics work | ML-S11, ML-S12; ML-D1 to ML-D6; O1 at the minute cadence; O7 in full |

No part is built before its gate passes.

## Scope

- **In:** the generator and simulators, truth tables, dataset ids, hold-out design, scale;
  transaction history, features, training, registry, calibration, evaluation outputs,
  monitoring, review queue, rollout, model cards.
- **Out (explicitly):**
  - Each model's targets, gate numbers and build steps: the stage files.
  - Results tables for today's forecast: the Stage A plan (7.2, 7.3) and
    `ml-forecast-followup.md`.
  - Fair-lending and model-risk rules, tiers, sign-offs and decision records:
    [cross-compliance.md](cross-compliance.md).
  - Threats and controls: [cross-fraud-and-risk.md](cross-fraud-and-risk.md).
  - The authorization hot path. R1 and R2 (the latency budget and the policy), the rungs of
    the ladder, exploration and the load test are in the Stage D plan, 7.2. The replay tests
    for R3–R6 are in cross-fraud-and-risk.md ("Hot-path controls"). This file holds ML-D1 to
    ML-D6 only.
  - Real data of any kind, and what cannot be measured without real people: demand,
    retention, real unit economics, real fraud (decision 0003).
  - Production scale, and sequence models as the decision maker (requirements, "Not
    required").

## Synthetic data platform

Everything a real system would get from members, a card network, payroll processors,
chargebacks and analysts comes from here (requirements, section 7). There are no real users,
no real vendors in the loop and no real reviewers.

### Simulators

| # | Component | Stands in for | Starts | Simplest version that works | Upgrade when |
|---|---|---|---|---|---|
| ML-S1 | Account generator: personas and scenarios | Members and their money | A (exists) | `data/synth.py`: 5 personas in the default mix, 2 held out. `data/scenarios.py`: 8 scenarios | A stage needs behaviour it lacks. Or every scenario row passes with room on two releases running: it gets harder scenarios |
| ML-S2 | Export writer | Bank CSV exports | A | A test helper writes a generated account in each layout `data/importers.py` reads (6 named layouts and the generic one), imports it, and compares dates, amounts and ending balance to the cent. Files go to a temp folder, never to git. The Stage A plan builds the writers as `data/exporters.py`, under the layout ids `L1`–`L7` and with no bank's name (its step 2) | A layout fails the round trip |
| ML-S3 | Day-by-day feed on a simulated clock | Linked accounts delivering data over time | B | The demo's method: generate everything up front, show only rows dated on or before the clock's "today", through our own synthetic aggregator | The app must change what happens next: the generator is stepped a day at a time (Stage B plan, decision 17). Acceptance: with scenarios and reactions off, it reproduces `synth.py` for seed 42 exactly |
| ML-S4 | Payroll detail (G8) | Payroll processors and payment types | B: payment type and originator. C: the rest | Every deposit carries a payment type (payroll, web or P2P), an originator id for payroll, and a non-round net amount | With payroll checks on (U5), fake payroll gets through in over 50% or under 5% of attempts (proposed): too easy or too hard to tell apart |
| ML-S5 | Protected-group attribute (G7) | Protected groups | C. In B only if the generator has it at the Stage B freeze: reported, not gated | One attribute per synthetic user, kept in the truth tables. One setting ties it to income type and level | Parity tests need matched pairs (U14): the same cash-flow history under each group value |
| ML-S6 | Counterfactual outcomes (G6) | What would have happened otherwise | B: alerts. C: advances | B: for every alert, what happens with no alert. C: for every advance decision, repaid or not at each limit on the ladder. The Stage C plan replays a stratified sample instead, 400 or more decisions per stratum, weighted back by each stratum's sampling rate: a compute choice (its decision 14) | D: for every authorization, fraud or not had it been approved; for a step-up, whether this user would have passed |
| ML-S7 | Label simulator (G5) | Chargebacks, disputes, returned payments, repayment | C | Every outcome has the time it happened and the time it arrives. Stand-in signals arrive first: failed verification, returned payment, dispute | D: chargebacks arrive after 15–45 days; card freeze and network fraud alerts join the stand-in signals |
| ML-S8 | Attack personas (G3, G4) | Attackers | C | Fake payroll that unlocks an advance and cashes out; takeover soon after payday; rings that share devices and accounts. Every attack is labelled in the truth tables | D: card-testing bursts (15–20 attempts in about 2 seconds); fraud at 0.1–0.5% of authorizations, set in config |
| ML-S9 | Simulated reviewers (O6) | Human analysts | C | Analysts with four settings: accuracy, speed, disagreement and anchoring bias. Their labels arrive late and are stored apart from the truth | A queue question needs more behaviour, such as backlog or fatigue |
| ML-S10 | Mock services | Partner bank, payment rails, KYC | C | Mocks in the repo with a written failure list (timeouts, returns, duplicates). Never live accounts | You add a vendor sandbox adapter (Stage C plan, decision 6). A sandbox is the most we ever use |
| ML-S11 | Card-network simulator (G1, G2) | Card network and authorizations | D | Authorization requests timestamped to the second: amount, merchant category, card-present or online, device, merchant. Also duplicate retries with one trace id, timeouts and network fraud alerts | The load test needs more volume than one run holds (ML-S12) |
| ML-S12 | Load replayer (R8) | Production traffic | D | Replays a recorded synthetic authorization file at 1,000 and 10,000 per second | None planned |

### Rules that keep the data honest

| # | Rule | Starts | Simplest version that works | Upgrade when |
|---|---|---|---|---|
| ML-S13 | Versions and dataset ids | A | A version string in the generator and a manifest beside each dataset. Every report prints the dataset id | The registry starts (ML-B4): no model is registered without its dataset ids |
| ML-S14 | Truth tables kept apart | A | `labels_*` files that modelling code never reads, by convention (today) | The first trained model (ML-B3): a test fails the build if pipeline or modelling code imports the truth loader. In the app the truth sits in its own database schema, which the pipeline's role cannot read |
| ML-S15 | Hold-out design | A | Gate numbers on fresh seeds; held-out personas | The first trained model: a sealed pack, leave-one-scenario-out and held-out parameter ranges. A second generator, if you decide so |
| ML-S16 | Realism and difficulty checks | A | Unit tests, a reading check by you, and "the baseline must fail" | Each new simulator passes its own acceptance checks before it is frozen |
| ML-S17 | Limitation line | A | One fixed sentence in every report, model card and page | The registry refuses a card without it |
| ML-S18 | Scale rule | A | At least 400 events behind every reported rate | None planned |

### What exists today

On `main` at `db47bf4`. Every result is on synthetic data.

| Piece | Where | Facts |
|---|---|---|
| Generator | `ml/src/shortfall_ml/data/synth.py`, `ml/configs/synth.yaml` | Seed 42, 500 accounts, 180 days from 2026-06-01, 223,162 transactions. Five personas: gig 30%, hourly 30%, freelance 15%, two jobs 10%, salaried 15% |
| Scenarios | `data/scenarios.py`, `ml/configs/synth_hard.yaml`, `ml-hard-scenarios.md` | 8 scenarios and 2 held-out personas (`tipped`, `seasonal`), labelled in `labels_scenarios`. Hard config: seed 1207, 500 accounts, each scenario at probability 0.2 per account, each held-out persona at 9% of accounts |
| Truth tables | `labels_transactions`, `labels_recurring`, `labels_scenarios` | Modelling code reads only `transactions` and `accounts` |
| Backtest | `eval/backtest.py`, `eval/metrics.py` | Weekly forecast dates from day 60, 14-day horizon. Standard set: 8,000 forecasts; 6,852 start at or above $0; 418 of those go below $0 within 7 days (6.1%). Forecasts dated before an account opens are left out |
| Forecast and alert | `forecast/simulate.py`, `risk/shortfall.py` | The simulation with fix 1: pooled expense shocks, pooled income drops, a range calibration. One threshold, `DEFAULT_THRESHOLD = 0.10`, which you chose: at 0.05, hourly accounts reach 1.00 false alarms per user per month |
| Reference pool | `eval/backtest.py` (`reference=`), `run.py` | The pooled rates and the calibration can come from a separate population. `run.py`: 300 accounts, seed 42, the 180 days ending at the forecast date. The recorded measurements: 300 standard accounts on seed 4242, which no report scores. The Stage A plan's step 9a puts one reference population (seed 4242, standard config) on both roads. The demo pools over its own customers |
| Result, standard set | `ml-forecast-followup.md` | Reference pool, threshold 0.10: 93% of shortfalls caught 7 days ahead; 0.38 false alarms per user per month (worst income type: gig, 0.51); P10–P90 coverage 0.82 against a target of 0.80; error $292. The tag `stage-a-v0.1` read the same 93% and 0.38 at a threshold of 0.05, before fix 1, with coverage 0.71 |
| Result, hard set | Stage A plan, 7.3 (the main measurement); the same file | On 8 development seeds: 84.6% caught at 0.38 false alarms, coverage 0.73, error $392. At 0.10, `cold_start` (41.3% caught) and `shock_cluster` (41.5%) are under 60%. The follow-up file reads coverage 0.74 and error $378 on seed 1207 alone |

### Versions and dataset ids (ML-S13)

Built 2026-12-09 (`ml-dataset-id.md`): the version string, the dataset id, the manifest and the checksum guard. The gate report prints every seed's id with ML-S17's sentence (`ml-gate-report.md`). Not yet: the card, and the id in `run.py`'s saved messages (Stage A step 4) (ML-A1).

| Piece | Rule |
|---|---|
| Version rule | Major: default data changes, so Stage A's numbers move. Minor: new personas, scenarios or truth tables with defaults unchanged, as the scenarios merge did. Patch: no data changes. Proposed: 1.0.0 before that merge and 1.1.0 today. Fix 1 changed the forecast, not the generator. The Stage A plan's step 1b replaces two lender names, so generated descriptions change while every amount and date stays. Decided: 1.2.0, a minor bump, if Table A is unchanged as that step requires, and a major one if it moves (decision 3) |
| Frozen tags | `gen-v2` in Stage B, `sim-v1` in Stage C, `sim-v2` in Stage D. Each maps to one version string, and the dataset id carries it. Simulators (ML-S3 to ML-S12) are versioned the same way, and tagged before the model work they will judge begins |
| Dataset id | `gen<version>-<first 8 characters of the config hash>-s<seed>`. The hash covers every config field: changing only `n_accounts` changes which accounts get which scenarios |
| Manifest | `manifest.json` beside the data: generator version, commit, config hash, seed, row counts. It stays out of git with the data. The id goes into every report, model card and registry entry, and anyone can regenerate the data from it |
| Guard | CI generates 30 accounts and compares a checksum with a committed value. A changed checksum without a version bump fails the build |
| Approval | You approve each generator or simulator version, on the pull request that bumps it and updates its card: `ml/model_cards/generator.md`, or the simulator card the stage plan names. First an agent that did not write the change reruns the checks of ML-S16 (proposed). Until you approve, three things are blocked: the freeze tag, training of any model that version will judge, and any gate number on its datasets. Development runs are not |

### Reproducibility: how "rebuilt to the last digit" is met

| What | Rule | Today |
|---|---|---|
| Library versions | One lock file with hashes per Python package, installed exactly. The manifest records its hash and the Python version | Missing. `ml/pyproject.toml` gives ranges (`numpy>=1.26,<2.1`) and there is no lock file, so one commit can install different libraries on two days. FR-A3 adds the lock files |
| Random draws | Every draw comes from a seeded generator, and the seed is printed with the result | Met: `simulate_forecast` and the backtest take a seed, and the generator takes the config seed |
| Training, from ML-B3 | Deterministic settings in the training config (proposed): fixed seeds, LightGBM's `deterministic` mode with a fixed row-wise or column-wise build, one thread | Not built |
| LLM text, from ML-B8 | An LLM call cannot be repeated. Every output is stored with its message row, and a number about LLM text is rebuilt from the stored outputs | Not built |
| The machine | Gate numbers are made in the repo's `test` container, with its base image pinned by digest (FR-A3). In that image, on a laptop or in CI, they match to the last digit. Outside it they match to the digits a report prints: rates to 0.1 point, dollars to $1 (proposed). A wider gap is a bug to explain, never a new result Met: `python:3.12-slim` is pinned by digest in the `Dockerfile` (infra-pin-rest.md) |

The check: the Stage A plan's gate command pins the seed-42 row in a test (FR-A9). A moved
digit fails the build.

### Truth tables and counterfactuals (ML-S14, ML-S5, ML-S6)

Synthetic data has one strength real data never has: the generator knows the truth,
including what would have happened under every action not taken (G6). Methods that are
taken on faith with real data can be checked here.

| Truth table (names from C on are proposed) | Holds | Requirement | Starts |
|---|---|---|---|
| `labels_transactions`, `labels_recurring` | The true recurring stream of each transaction | — | A (exists) |
| `labels_scenarios` | Scenario, start and end date per account: the cause of trouble | U16 | A (exists) |
| `sim_truth_daily` (Stage B plan) | The true balance each day, and what happens with no alert | G6 | B |
| `labels_groups` | The protected-group attribute of each user | G7 | C |
| `labels_attacks` | Attack persona and episode of each attacker event | G3 | C |
| `labels_outcomes` | Each outcome, when it happened and when it arrives | G5 | C |
| `labels_counterfactual` | The outcome of every action not taken, per decision | G6 | C |
| `labels_traits`, `labels_pay` (Stage C plan) | Hidden behaviour traits drawn once per user; true pay sources and true wages earned | U16, G8 | C |
| `labels_breaks`, `labels_identities` (Stage D plan) | The injected differences between our ledger and the mock bank's records; the second table's content is set in that plan | — | D |

**Truth checks.**

| Check | Method being checked | How the truth checks it | Pass (proposed) |
|---|---|---|---|
| Policy evaluation (R7) | Clipped or self-normalized IPS; doubly robust | Estimate a candidate policy's value from logged decisions and logged probabilities. Compare with its true value from `labels_counterfactual` | Over 20 seeds, the estimator's 95% interval holds the true value at least 18 times |
| Exploration (U4, R7) | Capped exploration | The true dollar cost of the exploration slice, and the true gain of a model trained with it against one trained without | Reported, not gated |
| Fairness (G7, U6) | Approval-rate ratio measured on what a lender can see | The true approval rate per group among users who would have repaid, next to the observed ratio | Observed ratio within 0.05 of the true one, or the gap is explained in the card (CO-C4 gates it) |
| False declines (M1, O6) | The estimate from the 5–10% audit sample | Compare with the true share of declined events that were fine | The truth lies inside the audit estimate's interval |
| Label maturity (M3) | Censoring of unmatured outcomes | Metrics on matured labels against the truth. A planted pipeline that counts unmatured rows as negatives must be caught | The censored pipeline's interval holds the truth; the planted one is flagged |
| Reason codes (U16) | Faithfulness | The top reason code against the generator's cause label | Match rate reported per cause. The Stage C plan sets the target (its 7.6) |

Rules:

1. Training, tuning and serving code see only what a real system would see: the outcomes of
   actions taken, after they arrive.
2. The truth is read only by the evaluation harness and the checks above. G7's attribute is
   never a model feature.
3. Every evaluation shows two columns: the estimate a real system would have, and the truth.
   The gap between them is a result in its own right.
4. Models are chosen and tuned on the first column only. If they were chosen on the truth,
   the methods would never be practised.

### Hold-out design (ML-S15)

| Level | What is held out | What it catches | Status |
|---|---|---|---|
| 1. Time | The 14 days after each forecast date (weekly rolling origin) | Use of the future | Exists (`eval/backtest.py`) |
| 2. Accounts | Fresh seeds that no model or threshold has seen. A new seed is a free new test set | Tuning to particular accounts | Missing. The threshold of 0.10 was chosen on seeds 42 and 1207, so every number on them is a development number. The Stage A gate closes it (ML-A2): one gate seed, picked after the freeze |
| 3. Personas | `tipped` and `seasonal`: never in training, tuning, feature design or pooled priors | Reliance on the 5 default income patterns | Exists (`HELD_OUT_PERSONAS` in `data/synth.py`) |
| 4. Scenarios | Leave one scenario type out of training, test on it, repeat for all 8 | Learning each scenario's signature | From ML-B3 (proposed; reported, not gated) |
| 5. Parameters | Train inside a range, test outside it: for example `income_drop` at 50–70% in training and 30–50% in testing | Failure a little outside what was seen | From ML-B3 (proposed; reported, not gated) |
| 6. Sealed pack | Income types, scenarios and attacks written by an agent that writes no model code, on their own branch, opened once at the review | Builders testing on their own ideas | Each stage plan sizes its pack (its section 2): income types and scenarios in B, scenarios and an attack variant in C, attack variants and ledger breaks in D |
| 7. Generator | A second generator, written from the persona descriptions alone | Habits of `synth.py` itself | Your decision (Stage B plan, decision 12: reported, not gated) |

Rules:

1. Gate numbers come from gate seeds. The reviewer picks them after the code is frozen.
2. Thresholds, calibration and hyperparameters are fitted on tuning seeds only, then applied
   unchanged. `eval/scenarios.py` does a weaker form today: given no threshold, it fits one
   on the control group of the run it reports.
3. At least 2 personas are held out at all times. If one is promoted into training, a new
   one replaces it.
4. Every report says what was held out.
5. Anything pooled across accounts is fitted on tuning seeds, or on the scored population's
   own past up to the forecast date: fix 1's shock rates, income-drop rates and range
   calibration. Cold-start priors come from training accounts only, never from held-out
   personas. So the rule allows two sources, and they differ: on 8 development seeds at
   0.10, cold start is 41.3% caught through the reference population and 53.4% pooled over
   the scored accounts (the Stage A plan, 7.4, finding 12). On seed 1207 alone at 0.05,
   `ml-forecast-followup.md` reads 53% and 60%. Gate numbers use the stricter one: the
   reference population (seed 4242, standard config; the Stage A plan's decision 4), never
   the gate set (decision 15). It is built, as the backtest's `reference=` option. Two
   paths still pool over what they score: the demo, whose own
   customers are all it has, and `eval/scenarios.py`, until the gate report passes
   `reference=` (ML-A2).

### Realism and difficulty checks (ML-S16)

There are no real users to compare against, and none may be used. The scenarios plan says
the generator "has to keep getting harder rather than more 'realistic'". So realism here
means seven things that can be checked. The Stage B plan (7.2) runs its own list at its
generator freeze; where the two overlap, the numbers below are the same.

| Check | How | Pass (proposed) |
|---|---|---|
| Consistent | Unit tests: balances add up, labels match the data, the same seed gives the same data, defaults unchanged | All pass (`ml/tests/test_scenarios.py` covers the scenarios) |
| Plausible to a reader | You read 4 generated statements per income type and mark what a real statement would not show. Stage A: 28, with the 2 held-out types, in the Stage A plan's reading pack. Stage B: 20, for the 5 default types, before `gen-v2` is frozen | Each mark becomes a generator issue. At most 1 mark in 10 statements, so 2 of 20 |
| Assumptions written down | A generator card, `ml/model_cards/generator.md`: every parameter, its value and its source. Today every source is "our guess" | No parameter without a row. A published aggregate you approve may replace a guess (Stage B plan, decision 10) |
| Neither too easy nor impossible | The naive baseline must fail, and an oracle must pass. The oracle reads the generator's true settings for a user but not its future random draws (Stage B plan, section 2) | Repeat-last-week stays under 60% caught (22% at the Stage A tag). Where the oracle itself catches under 75%, that row's pass mark is 0.8 × what the oracle catches |
| No tells | A scenario must not show before it starts, nor be given away by its wording. Diagnostic: a small classifier tries to tell scenario accounts from control accounts on data before `start_date` | It does no better than chance (AUC 0.45–0.55; a diagnostic, never a model metric). Known tells today: `shock_cluster` uses 4 descriptions found nowhere else; a replacement job after `job_loss` pays on a Tuesday or Thursday from 4 employers found nowhere else |
| Stable under our guesses | Gate rows are re-run with each main setting moved by 25% either way: spending level, expense-shock rate, pay variation (Stage B plan, 7.2) | A result that flips is flagged in the gate report |
| In the configured band (G4, G8) | Measured after generation: the fraud share of authorizations; the share of payroll deposits with non-round amounts; how often fake payroll passes the payroll checks | Fraud share inside 0.1–0.5%. Honest payroll keeps today's share of non-round amounts: 98.9% of 3,575 payroll deposits (Stage C plan). Fake payroll passes in 5–50% of attempts (ML-S4) |

The "no tells" check matters from ML-B3 on. Today's forecast only resamples past cash flows,
so it cannot read a description. A trained model can.

### What the numbers cannot say (ML-S17)

- **A model that passes handles the generator, nothing more.** Decision 0003: "Models trained
  on it learn its assumptions; every evaluation says so."
- **Assumptions a model can lean on,** all from `synth.py`: gig payouts land every Monday;
  hourly pay lands every other Friday; rent posts on day 1–3 and at most 2 days late;
  spending halves when the balance is under 10% of monthly income; unexpected expenses
  arrive independently at 0.4% a day, $200–$1,200 each; each fall below $0 costs one $35 fee.
  Every account opens on 2026-06-01, so days of history and day of month move together.
- **The baseline is flattered too.** The simulation works much as the generator does: a
  schedule plus random spending (Stage B plan 7.1). Fix 1 goes further: it fits shock rates,
  income-drop rates and a range calibration to a generated population.
- **The fixed sentence** for every report, card and page: "Measured on synthetic data
  (dataset `<id>`). It shows the model handles our generator. It says nothing about real
  people."
- **Rates we write are inputs.** How often simulated users open and act on alerts (Stage B),
  repayment and default (Stage C), attack rates and reviewer accuracy (Stages C and D) are
  settings. Results on them are reported across a range of settings, never as one number.
- **Not measurable at all:** demand, retention, real unit economics, real fraud.

### Scale: synthetic users needed at each stage (ML-S18)

Synthetic users cost seconds, so sample size is a choice. **The rule: at least 400 events
behind every reported rate.** That gives ±5 points at 95% confidence
(n = 1.96² × p(1 − p) ÷ 0.05²: 369 at p = 0.6, 384 at p = 0.5). A rate on fewer than 100
events (±10 points) is printed with its interval and cannot pass or fail a gate.

**Why: small rows mislead.** The recorded hard-set results rest on 500 accounts. Reruns for
this file on 2026-12-08 put counts beside them, and repeat them at 4,000 accounts: same
code, reference pool, 300 simulations per forecast. They are not recorded in the repo.

| Hard set, threshold 0.05 | 500 accounts, as recorded | 4,000 accounts |
|---|---|---|
| `cold_start` | 53% caught: 8 of 15 shortfalls (95% interval 30–75%) | 66%: 143 of 218 (59–72%) |
| `shock_cluster` | 63% caught: 29 of 46 (49–75%) | 55%: 198 of 359 (50–60%) |

The two rows swap sides of the 60% bar when the sample grows. At the shared threshold of
0.10 both stay under it at both sizes: 40% and 48% at 500 accounts, 45% and 45% at 4,000.
The same happened before fix 1 to the figure requirement C2 used to quote: 20% on 15
shortfalls at 500 accounts, 46% on 219 at 4,000. The main measurement is the Stage A plan's
7.3, on 8 development seeds with counts and intervals: at 0.10, `cold_start` 41.3% of 189
shortfalls and `shock_cluster` 41.5% of 400. C2 now quotes it.

Measured cost at `db47bf4`, 4,000 hard-config accounts × 180 days: 43 seconds to generate
and 129 seconds to backtest with the reference pool. Without the pool the backtest takes 84
seconds: the pool adds about 45 seconds a run, whatever the size.

| Stage | What is measured | Rarest cell today | Synthetic users needed (estimate) | Compute (estimate) |
|---|---|---|---|---|
| A | Share caught, per scenario and persona | `cold_start`: 218 shortfalls from 835 affected accounts at 4,000. Salaried, on the standard set: 7 shortfalls from 77 accounts | The hard config at 12,000 accounts × 180 days (about 71,000 user-months): every scenario row passes 400. Two optional runs: salaried only, 4,400 accounts on the standard config; cold start only, 5,000 accounts for the three cold-start stages (C1). The Stage A gate needs neither (note 1) | About 7, 3 and 3.5 minutes. The first was about 5.5 minutes before fix 1 |
| B | The same rows for trained models; calibration per segment (U11) | The same | Gate sets on fresh seeds: the gate job adds users until every gated cell holds 400 shortfalls (Stage B plan, section 2). Training: that plan's replay cohort, doubled until the headline on the open sets moves by under 1 point (proposed; note 2) | Minutes per training run |
| B | 1,000+ user-months through the app (the gate into C) | — | 1,000 user-months hold about 230 shortfalls under weekly scoring: ±5 to ±6 points on the total, and too few for segment rows. The Stage B plan runs many more through a replay cohort on a fast clock (its section 6) | Open: the replay's pipeline speed is not measured (Stage B plan) |
| C | M1 metrics for each product's default model; fairness by group (G7) | Cover defaults (note 3) | The Stage C plan's start sizes, with a harness that adds users until every gated rate rests on 400 events. Each group needs 400 applicants | Open: the closed loop runs the pipeline every simulated day. The Stage C plan measures it and sets the budget (its decision 14) |
| D | M1 metrics per attack persona at natural rarity (G4) | Fraud at 0.1–0.5% of authorizations | Two counts per persona: 400 fraud authorizations and 400 episodes. One card-testing burst is 15–20 authorizations, so 400 bursts are 6,000–8,000 fraud authorizations. At a 0.5% fraud rate those sit in 1.6 million authorizations: about 5,000 users × 180 days. At 0.1% it is 5 times that | Open until ML-S11 exists. The Stage D plan carries the estimate and measures it |
| D | p99 under load (R8) | — | 10,000 per second for 10 minutes (proposed) is 6 million authorizations: generated once, replayed by ML-S12 | Open |

1. At the gate set's size, all salaried accounts together held 765 shortfalls and the
   smallest gated group, seasonal, 656: measured in the Stage A plan's batch of 12,000
   accounts on development seed 11 (its 7.3 and 7.5). Cold start by stage is measured in
   Stage B.
2. The replay runs 12 months, because 180 days from June cover no winter: `seasonal` is
   never seen across a year.
3. The Stage C plan estimates about 0.05 cover episodes per user-month. At a 4% default rate
   its three held-out populations hold about 270 cover defaults (estimate). Recall-type
   metrics need 400, so its sets grow to 1.5 to 2 times the start size.

## Evaluation rules for every model

These are standard outputs: every evaluation report and model card carries them, and the
registry refuses a release without them. The requirement text is in
[requirements-risk-ml.md](requirements-risk-ml.md); the "Rule" column is its short form.

| Requirement | Rule | Applies to | Standard output | Test |
|---|---|---|---|---|
| M1 | Headline metrics: PR-AUC, recall at a fixed false-decline rate, dollar-weighted recall, expected dollar loss, calibration error (ECE). Never accuracy or ROC-AUC | Fraud and underwriting (C, D). The shortfall classifier (B) keeps the memo's headline (share caught at no more than 1 false alarm per user per month) and adds PR-AUC and ECE (proposed) | One metrics table with counts and 95% intervals, resampled by user | The report code has no accuracy or ROC-AUC row |
| M2 | Train on the natural class balance. Or keep a share r of negatives and add ln(r) to the predicted log-odds. No SMOTE: it breaks calibration | Every trained classifier | The class balance and r | CI: a model trained at r = 0.1 with the correction has ECE within 0.01 of the same model at r = 1 (proposed) |
| M3 | An outcome counts only when its arrival window has closed. Younger rows are censored, never counted as negatives | Every model with late labels: shortfall labels (B), repayment (C), chargebacks (D) | The maturity cut-off date and the share of rows censored | The planted-pipeline check above |
| M4 | Feature joins are point in time. The served vector is logged with each decision, and training reads the logged vectors ("log-and-wait") | Every model from B | The share of logged vectors that equal the recomputed ones (target 100%) | A transaction dated tomorrow must not change today's features; a late arrival must not change a past vector |
| U8, U9 | Family ladder: a logistic baseline and fallback, a monotone GBM, then an optional hybrid (ML-C2). A step ships only if it beats the one before on held-out scenarios by more than the interval | Underwriting. Other models use the same table with their own baseline (model index) | The family comparison table | The release check reads the table |
| U10 | Each feature's direction is declared in config. A sweep test fails on any reversal | Underwriting, and any model with monotone constraints | The monotonicity table | ML-C3, in CI |
| U11 | Isotonic or Platt scaling for a GBM; temperature scaling for a sequence model. Reliability by segment and by cold-start stage (C1) | Every model that outputs a probability | Reliability table per persona, scenario and cold-start stage, with ECE | The stage file's limits (for Stage B, its row 4). Where a stage file sets none, proposed: ECE at most 0.02 overall and 0.05 in any segment with 400+ events |
| U13 | Reason-code stability: Jaccard similarity of the top-4 codes under ±2% changes to deposits, at least 0.8 (a proposal in the requirement) | Underwriting | Mean and 5th-percentile similarity on 1,000 accounts × 5 perturbations (proposed) | An evaluation step |
| U16 | Reason-code faithfulness: the top code against the generator's cause label | Underwriting | Match rate per cause, with counts, on one-scenario runs (ML-A4) | An evaluation step; needs one cause-to-bucket table |
| U15 | TreeSHAP runs in the asynchronous underwriting worker. KernelSHAP never runs on a synchronous path | Underwriting | Worker time per account, p50 and p99 | ML-C5 |
| U17 | The model card covers conceptual soundness, data, the monotonicity table, the family comparison, outcomes on held-out scenarios, reason-code stability, parity and faithfulness, and the monitoring plan | Models that decide money or block a user | The card (ML-C1) | The registry refuses a release with an empty section |

**Intervals.** Every interval is a 95% interval from a bootstrap over users: accounts are
resampled at least 1,000 times, with a printed seed (proposed). One account gives up to 16
forecasts, which move together, and rates per user (false alarms, coverage) have no simple
formula. For the share caught it agrees with the Wilson interval on today's data: within
7% in width on six rows checked for this file with 2,000 resamples, on the standard and
hard sets. So Wilson is a fair shortcut for that one measure.

## Monitoring, review and rollout

Time is the simulated clock, except latency, which is real time under replayed load. In a
synthetic system drift happens only when we cause it. So every monitor is tested by a drill:
plant the fault, and the right alert must fire.

| Requirement | What | Starts | Simplest version that works | Upgrade when |
|---|---|---|---|---|
| O1 | Three cadences: minutes, hours, weeks | B (Stage B plan 7.10) | Minutes: sync and page errors, queue age, LLM fallback rate, missing feature values, alerts per run. The "hours" tier runs with each nightly run: input drift, score shift, data integrity. Weeks: matured 7- and 14-day outcomes, calibration, parity | C: weeks add repayment and fairness; the nightly tier adds stand-in labels (G5). D: the nightly tier becomes hourly, and minutes add p99 latency and action rates |
| O2 | Drift metrics, weighted by SHAP importance: PSI for binned features and scores, Jensen-Shannon for categories, Wasserstein for heavy-tailed amounts | B (ML-B6) | PSI on the memo's income-volatility features and on the score, unweighted. Alert above 0.2, a common rule of thumb (proposed) | The first GBM is live: weight by its SHAP importance. Categories and dollar amounts arrive: add the other two. The Stage B plan's monitoring step (its step 29) builds the drift measures. Proposed here: all three, with the last two limits set after 14 days of live data |
| O3 | Data-integrity alerts kept apart from behaviour drift | B | Daily counts of missing and zero values per feature, and a feed-gap alarm, on their own alert channel | D: timeout spikes on the hot path |
| O4 | Drift by segment | B | By persona and cold-start stage (C1) | D: card-present against online, and high-risk merchant categories |
| O5 | Loss and fraud curves by origination week, at days 1, 3, 7, 14 and 30 | C | One table per simulated week of advances | D: the same for card fraud |
| O6 | A review queue ranked by dollars × uncertainty × chance of acting in time, with a 5–10% audit sample. Reviewers see the evidence, not the score | C | A case table, the ranking function, and simulated reviewers (ML-S9), two per audited case, with their agreement measured | D: authorization alerts join the queue |
| O7 | Rollout: shadow, then 1%, 10%, 100%, each step gated. Rollback is one config change | B | Shadow, then 1%, 10% and 100% of users by user-id hash, gated on nightly run time, the change in alert rate and the fallback rate (Stage B plan 7.10). Status lives in the registry (ML-B4), so rollback is one field | C: the gates are the worker's time per account, the guardrail's p99, the change in the share of applicants with no limit, and the fallback rate (Stage C plan, section 7, "Monitoring and rollout"). D: p99 latency, the change in decline rate and the fallback rate |
| O8 | A playbook for each alert | B | One table in the repo: alert, automatic action, message to you. The Stage C plan's automatic pauses are its first rows | A new alert is added: no alert without a row |

Drills (all proposed):

- **Drift.** Switch a scenario on for 30% of live users on a date the pipeline is not told.
  The drift alert fires within 7 days (Stage B plan, row 8). On an unchanged feed it fires
  at most once in 90 simulated days.
- **Integrity.** Blank one field for one day. The integrity alert fires that day and the
  drift alert stays quiet.
- **Rollback.** Flip a live model back. It takes one config change and holds from the next
  run. How often is set by the model's tier: the tier table in
  [cross-compliance.md](cross-compliance.md), "Model risk by stage".
- **Review queue,** which only simulated reviewers allow. Run the queue with anchoring on,
  once showing the score and once hiding it; report agreement with the model and accuracy
  against the truth for both arms. Compare the queue's ranking with random order: dollars
  saved per 100 reviews. Analyst labels are stored with their source and never overwrite
  the truth: training may use them, as a real system would, and evaluation uses the truth.

## Stage A

**Synthetic pilot: weekly forecasts on held-out synthetic personas. No gate to start. The
kill/continue review is on 2026-12-22.**

Already built (tag `stage-a-v0.1` and later merges): merchant cleaning by rules, recurring
detection, the income profile, three forecast methods, the rolling backtest, fix 1 and its
follow-up, the shared threshold, the weekly message from a template, the bank export
importer and `run.py`.

| # | Part | Needed by | Simplest version that works | Upgrade when | Owner |
|---|---|---|---|---|---|
| ML-A1 | Dataset id on every result (ML-S13) | The review | `data/synth.py` writes `manifest.json`; the backtest, the scenario report and `run.py` print the id | ML-B4 | agent |
| ML-A2 | Gate protocol: tune on one seed, report on another, at scale (ML-S15, ML-S18) | The review | Built at `db47bf4`: the backtest leaves out forecasts dated before an account opens, draws past weeks only from open days, and takes a reference pool. `--seed`, `--threshold` and the reference pool are in `eval.scenarios` (2026-12-09, `ml-gate-report.md`). Still to build: a gate config of 12,000 accounts with a seed picked after the freeze. The threshold is the shared 0.10, applied unchanged | ML-B3: tuning seeds also fit calibration and hyperparameters | agent |
| ML-A3 | Counts and intervals in every report | The review | Built 2026-12-09 (`ml-gate-report.md`): the gate report prints shortfalls caught and the 95% interval, resampled by account ("Intervals", above). Rows under 100 shortfalls print "too few to judge" | None planned | agent |
| ML-A4 | One-scenario runs | After the review: not needed for it | 9 runs of 1,000 accounts: each scenario alone at probability 1.0, and one run with none. About 12 minutes in all with the reference pool (estimate). Each row then has one cause, which U16 also needs. No numbered step: the Stage A plan runs them at its first rehearsal if the gate report has merged, and its gate does not read them (its 7.5) | A fix targets two scenarios at once | agent |
| ML-A5 | Reliability table for the shortfall probability | The review | Built 2026-12-09 in the gate report (`ml-gate-report.md`). From the backtest (`prob_short_7` against `actual_short_7`), 10 bins, with counts. Decision 0003 lists calibration among the gate measures. A stated chance of 0.10 now sends the alert, so the low end of the scale matters most | ML-B5 | agent |
| ML-A6 | Forward scoring: forecasts written before the outcome exists, then scored | The pilot | `run.py --save` on synthetic accounts laid out as participant folders, moving `--as-of` a week at a time. A script scores saved forecasts once 7 days have passed. The result must equal the backtest for the same accounts and dates: the same warn decision and the same chances, and P10, P50 and P90 within 1 cent (the Stage A plan's test T5d). That is equality, not a tolerance: its steps 5 and 9a make both roads draw the same paths from the same pool | Stage B stores forecasts in a database (ML-B1) | agent |

- **Steps.** ML-S2 (the export writer) is also Stage A work. Every part but ML-A4 is built
  by a numbered step of [stage-a-concierge-forecasts.md](stage-a-concierge-forecasts.md)
  (section 10). The review needs ML-A1 to ML-A3 and ML-A5; the pilot adds ML-A6. Tests T1
  to T5, dates and outcomes are in that plan's section 2.
- **Two roads, two pools.** Today `run.py` builds its reference pool from seed 42 over the
  180 days ending at the forecast date, and runs 1,000 simulations. The recorded
  measurements used seed 4242 over the set's own dates, and 300. For ML-A6 the Stage A
  plan's step 9a gives both roads one reference population (seed 4242, standard config, 300
  accounts; its decision 4 states the window) and the same paths, so T5d can ask for
  equality.
- **Fix 1** is merged (PR #4, PR #5) and is in the code the review will judge. The Stage A
  plan records it as taken (its decision 4), and decision 1 here says the same.

## Stage B

**App with synthetic linked accounts. Turned on when Stage A passes its synthetic gates: at
least 60% of shortfalls caught 7 days ahead and at most 1 false alarm per user per month.**

The Stage B plan (7.2) freezes the generator as `gen-v2`. It turns on ML-S3 and the first
forms of ML-S4 and ML-S6, and adds four things:

| Addition, and why | Simplest version that works | Upgrade when |
|---|---|---|
| Messy delivery: history and point-in-time rules cannot be tested on clean files | A step after generation, off by default: pending then posted, a row 1–3 days late, a duplicate, a corrected amount, a removed row, a 3-day gap. Its own truth table, `labels_delivery` (proposed name) | A sandbox shows a failure we did not write |
| A full year, staggered starts: `seasonal` needs a winter, and today every account opens on 2026-06-01 | 12-month runs with opening dates spread out | None planned |
| Early account life: C1 needs forecasts at cold-start stages 0 and 1 | Accounts that link with no history, or with under 60 days of it | A cold-start stage's row has under 400 shortfalls |
| Reactions to alerts: the feedback loop needs users who open, act and respond | Rates set in config and versioned apart from the generator (Stage B plan 7.9). Accuracy runs keep reactions off | A result depends on a rate: it is reported across the plan's ranges |

| # | Part | Simplest version that works | Upgrade when |
|---|---|---|---|
| ML-B1 | Append-only transaction history | One Postgres table holding every delivered version of a transaction with the time we first saw it, on both clocks. The app's database role can insert and select, never update or delete; "now" is the latest version of each | The nightly run passes the Stage B plan's time limit |
| ML-B2 | Feature tables, point in time (M4) | A nightly job writes one row per user and day, once, built only from rows first seen by then and keyed on event time. A changed definition gets a new feature-set version. The features are the memo's list: income volatility, days since last deposit, minimum and median balance over 7, 30 and 90 days, bills-to-income ratio, spending speed after payday, overdraft and NSF counts, calendar effects | Stage D needs features fresher than a day (ML-D1) |
| ML-B3 | Weekly retraining (M2) | One job a week on replay and live data: build the set from logged vectors and matured labels, train, calibrate, evaluate on the open sets, write a candidate and a release report to the registry. Natural class balance: 6.1% of eligible forecasts are 7-day shortfalls on the standard set. A candidate goes live only under the four conditions below. The Stage B plan counts 3 weekly retrains before its freeze (its row 8) | A week's job needs a manual fix: the cause is fixed before the next run |
| ML-B4 | Model registry | One Postgres table: name, version, commit, dataset ids (training, tuning, gate), feature-set version, metrics per segment with counts, threshold, status (candidate, shadow, live, retired), approver, card path, and the model file. Every forecast, alert and message row stores the version that produced it | The file passes 50 MB, or a second service reads it: object storage |
| ML-B5 | Calibration (U11) | Isotonic regression fitted on a later period than training, on tuning seeds, one curve per cold-start stage. Reliability by persona, scenario and cold-start stage. For the range: one factor fitted on later data widens P10–P90 toward 0.80, checked overall and per scenario | A segment with 400+ events misses the stage file's limit |
| ML-B6 | Drift and integrity monitoring (O1–O4) | With each nightly run: PSI on the income-volatility features and on the score against the training period, by persona and cold-start stage, with an alert above 0.2. Missing values, zeros and feed gaps go to a separate channel. A breach holds the weekly release | As in the O2 row above |
| ML-B7 | Segment review before release | The per-scenario report, extended to trained models: a row per persona (7), scenario (8), cold-start stage (3), history band (under 30 days, 30–59, 60–89, 90 or more) and the control group. The memo's gig, hourly and salaried segments are rows in it. A rule assigns each user a segment from the income profile; how often it matches the true persona is reported. You sign the review | None planned |
| ML-B8 | LLM explanation checks | Four steps and a fixed suite (below) | A new prompt, model or message type: the suite reruns |
| ML-B9 | Feedback labels | One row per alert: sent, opened, response tapped, action seen, shortfall within 7 and 14 days. The trap: an alert that works erases the shortfall it forecast and looks like a false alarm. So "alerted, acted, no shortfall" is counted apart and never trained on as "no shortfall". The no-alert outcome (G6) gives every user's true answer | A recommendations model is planned (the memo says later): also record which option was shown |
| ML-B10 | Served-vector log (M4) | Every forecast row points to the feature row, model version and score it used. Training reads these rows once labels mature and never recomputes them | A feature is backfilled: it is computed by point-in-time join and must equal logged values on overlapping days |
| ML-B11 | Cold start in three stages (C1, C2) | A stage flag per user and day, computed point in time: 0 no pay deposit seen, 1 first pay deposit seen, 2 two or more with the rhythm confirmed. Until stage 2 the forecast borrows pooled priors from similar synthetic accounts in the training world. Each stage has its own calibration curve, threshold and report row. C2 replaces the memo's "until 30 days of history" (Stage B plan, 7.6) | A stage's row keeps failing with shared trees: that stage gets its own model |

**ML-B1 and ML-B2: six rules that keep history and features honest.**

1. **Known-by rule (M4).** A feature for day D joins on event time and uses only rows first
   seen by the end of day D.
2. **Label delay (M3).** A 7-day label is known on D+7 and a 14-day label on D+14. Until
   then the row is censored: not trained on, not scored, never counted as "no shortfall".
3. **Backfill.** History that arrives when an account is linked is marked `backfilled`. It
   is right by posted date, but it is not a record of what we knew then. Metrics are
   reported with and without it.
4. **Splits follow time.** Train on earlier days, test on later ones. A second test holds
   out whole users. The hold-out levels above add personas, scenarios and seeds.
5. **Rebuild test.** Features for sampled past (user, day) pairs are recomputed from the
   history and compared with the stored rows: 100% must match. It runs in CI on a small
   dataset, and on 1,000 sampled rows per release (Stage B plan, row 8).
6. **Deletion and reset.** The one exception to append-only. Disconnect and delete are
   product features that scripted users exercise: the rows go and a deletion record stays.
   A cohort can also be dropped and replayed from its seed. The rebuild test skips both.

Starting points for ML-B2 in today's code: `income_profile` (income volatility),
`daily_balances` (balance features), `detect_recurring` (bills and pay dates), `residual_net`
(spending after payday), and the fee merchant keys `OVERDRAFT FEE`, `NSF FEE` and
`RETURNED ITEM FEE`. Days since the last deposit and the calendar effects are new.

**ML-B3: four conditions for going live** (proposed). All must hold on open sets: seeds
other than the training and tuning ones. Otherwise the live model stays; at first that is
the calibrated simulation. A trained model that never beats it is a finding, not a failure.

1. It catches more shortfalls than the live model at the same false-alarm rate, by more
   than the 95% interval.
2. It has a lower Brier score than the live model, and calibration passes the stage file's
   limits (ML-B5).
3. No income type, cold-start stage or other row of the segment review (ML-B7) with 400+
   events is more than 5 points below the live model. Rows under the bar are named in the
   card as known failures. Today those are `cold_start` and `shock_cluster`.
4. It ran in shadow first (O7), and you approved it.

**ML-B8: LLM explanation checks.** The LLM explains. It never decides (memo).

1. Code builds a facts object for one user: the chance, low points, dates, upcoming bills
   and pay, the top reasons, and any option with its computed effect. An option such as
   "moving the $45 phone bill to the 5th avoids the shortfall" (memo) is a computed fact:
   the forecast is rerun with the bill moved.
2. The LLM turns the facts into plain language. It does no arithmetic.
3. The figure check runs in code on every message. Every amount, date, percentage, count
   and merchant name in the text must match a fact, after formats are normalised. A miss
   means one retry, then the template message (`messages/weekly.py`). The check is code,
   not a model.
4. The message row stores the prompt version, the LLM model, the output and the check
   result.

- **Suite.** 50 fixed cases at the first LLM message and 200 before the Stage B review
  (Stage B plan 7.8), each run 3 times: personas × situations (alert, no alert, a balance
  already below $0, no income found, cold-start stages 0 and 1), plus merchant names that
  carry instructions. Cases are facts objects rebuilt from a dataset id (ML-S13).
- **Measures** (proposed). 100% of suite outputs pass the figure check. The checker catches
  100 of 100 planted errors. Banned content (a decision, a promise, advice to borrow, a
  decline reason): 0, by rule check. You read 20 outputs before each prompt release.
- **Alarm.** More than 1% of a week's messages fall back to the template.
- **Inputs.** Computed values and merchant names only (CO-B4). The LLM never sets a limit
  or writes a decline reason (memo; Stage C plan 7.8).

## Stage C

**Simulated small cash advances. Turned on when Stage B passes its synthetic gates and
1,000+ synthetic user-months have run through the app.**

Simulators turned on: ML-S4 to ML-S10 in full. There are two products, each with its own
risk, model and limits (U1): overdraft cover and earned-wage advance. The Stage C plan owns
the simulator's behaviour assumptions and freezes them as `sim-v1` before model work starts.

| # | Part | Simplest version that works | Upgrade when |
|---|---|---|---|
| ML-C1 | Model cards (U17; decision 0001, rule 4) | One markdown file per model version under `ml/model_cards/`, written from a template by the training job: the sections U17 lists, the dataset and simulator ids, the limitation line and the approvals | The registry refuses a release with an empty section |
| ML-C2 | Family ladder (U8, U9) | Every underwriting training run fits the logistic baseline (weight-of-evidence bins, signed coefficients) and the monotone GBM on the same data, and prints one comparison table (M1 metrics with intervals). The GBM ships only if it wins by more than the interval. Otherwise the logistic model ships; it is also the fallback | The GBM has shipped and stopped improving: try the hybrid. The sequence model's out-of-fold score enters the GBM as one input with a positive monotone constraint. It stays only if it beats the GBM alone |
| ML-C3 | Monotonicity in config, sweep test in CI (U10, U2) | One feature table per model in `ml/configs/`: direction, reason bucket, note. The GBM's constraints are built from it, never typed twice. CI sweeps each constrained feature across its 1st–99th percentile on 1,000 sampled rows (proposed) and fails on any reversal. A second sweep checks that default risk never falls as the offered limit rises | A U-shaped feature such as hours since deposit: risk-ordered bins validated out-of-time, or unconstrained with a note in the table |
| ML-C4 | Reason-code evaluation (U13, U16) | Stability and faithfulness are computed on every evaluation and written to the card | None planned |
| ML-C5 | TreeSHAP in the asynchronous worker (U15, U7) | The underwriting worker computes the entitlement and its reason codes together and stores both. The synchronous guardrail only reads them. A test fails if the synchronous path imports the SHAP library | Worker time per account passes 1 second at p99 (proposed): shrink or cache the reference sample |
| ML-C6 | Fairness computation (G7, U6, U14) | From decisions and `labels_groups`: approval-rate and limit ratios per group, twin and matched-profile parity of reason codes, and the truth view. The rules and the sign-off are in [cross-compliance.md](cross-compliance.md), CO-C2 to CO-C6 | None planned |
| ML-C7 | Decision records and replay (U6, M4) | A pointer: CO-C7 in [cross-compliance.md](cross-compliance.md) owns the record, its fields and the rebuild check on 1,000 sampled records per release. This file adds one rule: the features in a record are the vector as served (ML-B10) | Stage D volume: CO-C7 asks for sampling by rate, not by count |
| ML-C8 | Policy evaluation harness (U4, R7, G6) | Runs a limit policy over seeds and assumption ranges. Reports clipped or self-normalized IPS and doubly robust estimates beside the true value | D: the same harness scores authorization policies |

Label maturity for repayment (M3), the review queue (O6) and weekly loss curves (O5) start
here; see the two sections above.

## Stage D

**Account and debit card, mock-first, with vendor sandboxes at most. Turned on when Stage
C's simulated advance economics work.**

Simulators turned on: ML-S11 and ML-S12; ML-S6 to ML-S9 extend to authorizations. The hot
path is not in this file. The Stage D plan (7.2) holds R1 and R2 and the design of the rest;
[cross-fraud-and-risk.md](cross-fraud-and-risk.md) ("Hot-path controls") holds the replay
tests for R3–R6.

| # | Part | Simplest version that works | Upgrade when |
|---|---|---|---|
| ML-D1 | Online and batch features agree (R3, M4) | Replay one simulated day through the online counters and through the batch job: 100% equal on de-duplicated events (G2) | Longer windows move to asynchronous updates: the test allows their stated lag |
| ML-D2 | Timing per step (R1) | Every scored authorization logs the time spent in ingress, rules, feature lookup, model and policy | None planned |
| ML-D3 | Fallback models and masked training (R4, R5) | The registry holds two more entries per scorer: a model on the request's own fields only, and the rules version. Training masks whole feature groups at random and feeds missing-value flags as inputs | Masking a group lowers the scores of attack traffic: fixed before release |
| ML-D4 | Late labels in training (G5, M3) | Rows younger than 45 simulated days are censored. Stand-in signals feed monitoring only | The wait costs over 5 points of recall on a newly injected attack persona, measured against the truth (proposed): use stand-in signals as early labels with a delay correction |
| ML-D5 | Exploration and policy evaluation (R7) | Exploration only in the uncertain middle band, capped, with the probability logged. ML-C8 checks the estimators against the truth | None planned |
| ML-D6 | Load test (R8) | ML-S12 replays at 1,000 and 10,000 per second; p99 must stay under 50 ms | None planned: production scale is not required |

## Model index

Targets live in the stage files. Where a stage file has no number yet, the proposal here
stands until it does. Each model's risk tier is in
[cross-compliance.md](cross-compliance.md), "Model risk by stage".

| Model | Stage | Method (source) | Baseline it must beat | Headline measures | Fails safely by |
|---|---|---|---|---|---|
| Merchant cleanup | A, exists | Rules (`clean/merchants.py`) | The raw description | On the standard set, 156,812 raw descriptions map to 69 merchants | An unknown description stays as its own payee |
| Income profile | A, exists | Sums and percentiles of weekly and two-week income | None: it describes, and feeds neither the forecast nor the alert | Not scored | It never stops a forecast: a window with no income gives a zero-income profile (fixed at `db47bf4`) |
| Recurring detection | A, exists | Cadence and amount rules | No detection: every flow treated as irregular, as ETS does | Precision 0.99, recall 1.00 at 60 days against `labels_recurring` | A missed stream only widens the range |
| Balance simulation | A, exists | Weekday-aligned 7-day block bootstrap of past net flows, plus detected recurring streams. Fix 1 adds pooled shocks, income drops and a range calibration | Repeat last week (22% caught at the tag); ETS (73%) | Share caught 7 days ahead at no more than 1 false alarm per user per month; P10–P90 coverage | A printed warning under 60 days of history |
| Alert rule | A, exists | One threshold on the simulated 7-day chance: 0.10, a single constant in `risk/shortfall.py` | ETS's chance at the same false-alarm rate | Share caught and false alarms per user per month, in each gated group | A wrong warning costs attention, not money |
| Weekly message | A, exists | A fixed template. No LLM | None. It is the baseline the LLM text must match | 0 figures that differ from the forecast record | No forecast, no message |
| Shortfall classifier, 7 and 14 days | B | LightGBM with isotonic calibration (memo) | The simulation at the same false-alarm rate, as it is and after the same calibration step (Stage B plan 7.4) | The same headline; PR-AUC and ECE added | Falling back to the simulation |
| Range forecaster | B | Quantile GBT or pooled time series (memo) | The simulation's range. Today: coverage 0.82 on the standard set; 0.73 on the hard set over 8 development seeds, with 0.35 for `cold_start`, 0.30 for `shock_cluster` and 0.40 for `job_loss` (Stage A plan, 7.3) | Coverage against 0.80, overall and per scenario | Falling back to the simulation |
| Cold-start priors, stages 0 to 2 | B | Pooled priors from similar synthetic accounts (C1, C2) | The simulation on `cold_start` at the shared threshold: 41.3% caught, on 189 shortfalls over 8 development seeds (Stage A plan, 7.3). This file's 4,000-account run read 45%, 99 of 218 | Share caught per stage | An "early estimate" label and a wider range before stage 2 (Stage B plan 7.6) |
| LLM explanation | B | An LLM rewords computed numbers (memo) | The template message | Figure-check pass rate on the suite; template fallbacks per week | Showing the template message |
| Rules before labels | C | Knockouts that stay for good, and soft rules that the models replace (Stage C plan 7.3) | One flat limit for everyone who passes the knockouts: $50 in the Stage C plan (7.3) | Loss inside the rules-phase budget | No entitlement when data is stale or a service is down |
| Overdraft-cover underwriting | C | Monotone GBM; logistic baseline and fallback (U1, U8) | Logistic regression on weight-of-evidence bins; the rules | M1 metrics | No cover; the logistic fallback |
| Earned-wage-advance underwriting | C | The same ladder, its own model and limits (U1) | The same | M1 metrics | No advance |
| Limit policy | C | Ladder, then capped exploration (U2–U4) | A fixed starting limit; the ladder alone | True margin minus true loss (G6), beside the IPS and doubly robust estimates | Keeping the current limit; missing data never raises one |
| Payroll checks | C | Rules on payment type, originator, amount pattern and employer-cohort repayment (U5) | No checks; a keyword rule | Share of fake payroll caught, at a fixed share of real payroll wrongly failed | No limit until payroll passes |
| Review-queue ranking | C | A formula: dollars × uncertainty × chance of acting in time (O6) | First in, first out | Loss dollars typed correctly or avoided per 100 reviews, against the truth | An unreviewed case takes the stricter outcome |
| Repayment timing | C | A rule on the posted deposit and the balance (Stage C plan 7.10) | One pull on the due date | Share of first pulls that work; pulls that leave the balance below $0 | No pull when the balance is unknown |
| Authorization scorer | D | Rules, then a GBM on entity features, then a policy on expected loss (R2); graph features across devices, payees and IP addresses (memo) | Rules alone on the same events; rules plus the model on the request's own fields (Stage D plan 7.2) | M1 metrics; p99 under 50 ms (R1) | The fallback ladder (R4) |
| P2P scorer | D | Gradient-boosted trees on sender, payee and link features (memo) | The payee rules of FR-D2 | M1 metrics, with delayed good payments in place of false declines | Rules on timeout |
| Cover and forecast on in-account data | D | The Stage C and Stage B models, retrained on what the account adds (Stage D plan 7.4, 7.5) | The same models unchanged | The Stage C and Stage B measures | The earlier model stays live until the retrained one beats it |

Rules that are not models are listed in the stage files: the early-pay rule (Stage D plan)
and the velocity rules ([cross-fraud-and-risk.md](cross-fraud-and-risk.md)). Sequence models
never decide. They appear only inside the hybrid (U9).

## Costs

| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Generation and backtests | $0 | $0 | Laptop and CI. Measured: 4,000 accounts in about 3 minutes with the reference pool |
| LightGBM, SHAP, statsmodels | $0 | $0 | Open-source libraries |
| Registry and feature tables | $0 | Part of the app's Postgres | No extra vendor. The host's price is an open question (Stage B plan) |
| LLM API for explanations and the 200-case suite | Not known | Not known | Provider and price are open. Use is about one weekly summary per user plus alerts, and 600 calls per suite run (200 cases × 3; Stage B plan, section 11) |
| CI minutes for gate runs and sweeps | $0 | Not known | Depends on the GitHub plan. The Stage A gate runs on a laptop, not in CI: about an hour in all (that plan's estimate, section 11), of which generating and simulating 12,000 accounts took 7.4 minutes at 500 paths (measured). So CI grows only by unit tests and sweeps |
| GPUs | $0 | $0 | None needed: no sequence model is planned before the hybrid step |

## Risks and open questions

| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| Models learn the generator, not people | Every number describes `synth.py` and the simulators | Nothing in this project: real data is ruled out. Reduced by hold-out levels 3 to 7 | Stated on every result from now |
| Does the Stage A gate read the total or every scenario row? | At 0.10 on the hard set the total passes (84.6% caught on 8 development seeds) while `cold_start` and `shock_cluster` sit at 41.3% and 41.5% (Stage A plan, 7.3) | The Stage A plan's decision 2. Decided 2026-12-09: those two, and the stated chance, are named known failures; Stage B rows 3, 2 and 4 pick them up | Decided |
| Recorded group figures rest on small rows: 53% and 63% on 15 and 46 shortfalls, on seed 1207 alone. Requirement C2 quoted 20% for cold start, from before fix 1; it now quotes the Stage A plan's 7.3 figure | Fixes are ranked on noise | The 12,000-account gate run with intervals (ML-A2, ML-A3); Stage B measures cold start by stage | 2026-12-22 |
| Fix 1 fits pooled rates and a range calibration to a generated population | The baseline now learns the generator too. A report that pools over the accounts it scores tunes on its own test data | Hold-out rule 5 and `reference=`. Open: `eval/scenarios.py` and the demo still pool over what they score | Before a gate number is made: the Stage A freeze, 2026-12-19 |
| `run.py` and the recorded measurements use different reference pools and simulation counts (Stage A, "Two roads, two pools") | Forward scoring (ML-A6) cannot equal the backtest until the two roads share one pool and their draws | The Stage A plan's steps 5 and 9a: one reference population (seed 4242, standard config) and the same paths on both roads. T5d then asks for equality | The Stage A freeze, 2026-12-19 |
| The message warns on the 7-day or the 14-day chance (`messages/weekly.py`). Reports score the 7-day alert only | A user gets warnings that no reported false-alarm rate counts | The Stage A plan's decision 3: warn on the 7-day chance only, or count both | 2026-12-10, that plan's date |
| Last-digit equality across machines is not promised by NumPy or LightGBM: floating point, threads and library builds differ | A gate number rebuilt elsewhere differs in a late digit, and the goal fails with no model change | The lock file and the pinned image (FR-A3); the seed-42 pin. If a laptop and the image differ at printed precision, the cause is found before the gate run | The Stage A freeze, 2026-12-19 |
| Closed. The Stage A plan's first draft printed Wilson intervals. It now resamples by account, 2,000 times with a printed seed (its 7.5), as this file does | None left: both plans print one interval per number. Wilson stays a shortcut for the share caught only ("Intervals") | The gate report prints the resampled interval for every measure | Closed 2026-12-09. Built in the Stage A plan's gate-report step |
| Scenario rows overlap, 1.9 scenarios per affected account | A row's failure may be another scenario's | ML-A4 | After the review, before fixes are ranked |
| A group attribute that is independent of everything makes every fairness number pass | The fairness check proves nothing | ML-S5's tie setting (decision 9), the planted-bias test and the tilt sweep in the Stage C plan | Before `sim-v1` is frozen |
| Counterfactual truth leaks into training | Results become unreal, and no test of ours may notice | ML-S14's import test and database role; rule 4 under "Truth tables" | From ML-B3 |
| Cover is rare (scale table, note 3) | Too few defaults for the cover model's recall and PR-AUC at the start sizes, and perhaps for a gradient-boosted model at all: the logistic model may ship for cover (U8) | The 400-event rule: the harness adds users, inside the compute budget (Stage C plan, decision 14) | The Stage C plan's simulator freeze |

Owned elsewhere, with their decisions:

- The Stage B plan: what counts as a synthetic user-month (its decision 9), and a second
  generator (its decision 12).
- [cross-compliance.md](cross-compliance.md): an outside LLM API under requirements section
  7 (its decision 14); real company names in generated descriptions, which merchant
  cleaning is tuned on (CO-A6, its decision 1); one person approving every release (its
  decision 11).

## Decisions needed from you

- [ ] **1.** Fix 1 in the frozen tag. Taken: it is merged (PR #4, PR #5) and on by default,
  it is in the tag whatever else is cut, and the Stage A review judges it (the Stage A
  plan's decision 4). Nothing is left to decide unless you want it reverted. The gate
  reading that used to share this number is that plan's decision 2, and this file follows
  it.
- [ ] **2.** Gate-run size: 12,000 accounts on the hard config, 400 events behind every rate
  (the Stage A plan's decision 5). Due 2026-12-10.
- [x] **3.** Generator versions: 1.0.0 before the scenarios merge, 1.1.0 for `main` today,
  1.2.0 once the Stage A plan's step 1b has replaced the lender names (a minor bump:
  descriptions change, amounts and dates do not), and one version string per frozen tag
  (`gen-v2`, `sim-v1`, `sim-v2`). **Decided 2026-12-09:** 1.2.0, provided Table A is
  unchanged as step 1b requires. The changelog says that the same seed gives the same data
  except for the renamed descriptions (the two lender names and the five strings in
  cross-compliance.md, decision 1).
- [ ] **4.** Who picks gate seeds: the reviewer, after the code is frozen. In Stage A that
  is you, on 2026-12-21 (the Stage A plan's decision 5).
- [ ] **5.** What counts as a synthetic user-month, and the clocks: the Stage B plan's
  definition (its section 6 and decision 9).
- [ ] **6.** Read generated statements for the plausibility check (ML-S16): 4 per income
  type, 28 with the two held-out types (estimate: 30 minutes). In Stage A they sit inside
  the Stage A plan's reading pack (its decision 8). Pass mark: at most 1 mark in 10.
- [ ] **7.** A second generator: yes or no, and when (Stage B plan, decision 12).
- [ ] **8.** Keep `tipped` and `seasonal` held out through all stages, replacing any that is
  promoted into training.
- [ ] **9.** How strongly the group attribute (G7) is tied to income type and level (the
  Stage C plan's decision 5). Due before `sim-v1` is frozen.
- [ ] **10.** Exploration caps (U4, R7): the Stage C plan's decision 8 for advances, and the
  Stage D plan's decision 9 for authorizations. 0% is allowed.
- [ ] **11.** Base settings for the simulated reviewers: accuracy, speed, disagreement and
  anchoring bias. Due before `sim-v1` is frozen.
- [ ] **12.** The LLM provider and a monthly cap (the Stage B plan's decision 8). Whether an
  outside LLM API is allowed at all is cross-compliance.md, decision 14.
- [ ] **13.** Who approves model releases, prompt versions, and generator and simulator
  versions. Proposed: you, each one (shared with the Stage B plan's decision 14).
- [ ] **14.** The limits this file proposes where no stage file sets one: ECE 0.02 overall
  and 0.05 per segment; PSI 0.2; 5 points per segment row; 1% template fallbacks in a week;
  AUC 0.45–0.55 for the no-tells check.
- [ ] **15.** The pool rule for gate numbers (hold-out rule 5). Proposed: every gate uses
  the stricter source, a reference population on a seed that is never scored, never the
  gate set. In Stage A that is seed 4242 on the standard config: its decision 4 asks the
  same and states the window. It is built as the backtest's `reference=` option.
- [ ] **16.** Reproducibility: gate numbers are made in the pinned `test` image, a laptop
  outside it must match to printed digits, and intervals are resampled by account. Due
  2026-12-19, the Stage A freeze.
