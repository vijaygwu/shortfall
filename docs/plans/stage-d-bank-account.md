# Plan: Stage D — bank account

Date: 2026-12-08 · Status: draft

Stage D builds the memo's bank account for synthetic customers: an account, a debit card,
early direct deposit and overdraft cover, against a mock partner bank, a mock card processor
and a card-network simulator, with a real-time authorization scorer at its centre. It worked
if two things hold on synthetic customers the system never saw. Our ledger and the mock
bank's records agree to the cent after 1,800 injected breaks. And the scorer answers within
50 ms at p99 while stopping 70% or more of injected fraud dollars.

**The plan on one screen.**

| | |
|---|---|
| Gate in | Stage C's review gives overdraft cover a CONTINUE, with a default model setting its limits |
| Built, in order | Simulators and mocks (steps 3–11); ledger, payments, cards and screens (12–32); the freeze (33–35); scorers (36–42, 45); launch check, soak and review (46–50) |
| Core ML | An authorization scorer: approve, step-up or decline within 50 ms at p99 (R1–R8; 7.2) |
| Single metric | 100% of 1,800 injected ledger breaks found by the next daily run, and every one closed by the end |
| Review | 14 weeks after day 0; 2027-09-14 at the earliest |
| CONTINUE needs all 15 lines | Among them: 70% or more of fraud dollars stopped, at 3 or fewer false declines per 1,000; p99 at or under 50 ms at 1,000 and at 10,000 authorizations a second; 80% or more of takeovers stopped; 99.9% uptime over 14 days; cover loss of 4% or less |
| KILL on any one | Under 95% of breaks found; a scorer no better than its best baseline; p99 over 100 ms; under 50% of takeovers, or of ring and mule accounts, stopped; cover loss over 8%. All KILL cells: section 2 |
| Size and cost | 50 steps; about 71–127 agent-days and 65 machine-hours (estimates). $0 of real money. Hosting, load-test machines and any sandbox: not known |
| Decide first | Decisions 1–7 and 14 (section 13) |
| Differs from | The memo buys a fraud score first: none is bought here (section 9). The plans index and the cross files now read as this plan does: mock-first, with one vendor sandbox as an optional adapter at most (decision 6) |
| Owns | The hot-path text for all plans: budget, policy, ladder, exploration, load test (7.2) |

All customers and all money are synthetic, for good
([decision 0003](../decisions/0003-synthetic-users-only.md)). Every threshold and
assumption below is a proposal for you to confirm (section 13). The results describe the
system inside its own simulated world and nothing more (section 3). Nothing here is legal
advice.

- **Ids.** Bare ids (G1–G8, M1–M4, U1–U17, C1–C2, R1–R8, O1–O8) are requirements in
  [requirements-risk-ml.md](requirements-risk-ml.md). `ML-`, `FR-` and `CO-` ids are parts
  of [cross-ml-platform.md](cross-ml-platform.md),
  [cross-fraud-and-risk.md](cross-fraud-and-risk.md) and
  [cross-compliance.md](cross-compliance.md). F8–F17 are the attacks injected here (section
  9). "Line N" is a row of the kill/continue table.
- **Words.** An *authorization* is a card payment waiting for our answer. *p99* is the time
  within which 99 of every 100 answers arrive. A *step-up* asks the customer to confirm a
  payment with a one-time code. A *false decline* is a good payment that we declined, or
  stepped up and lost. A *break* is a difference between our ledger and the partner's
  records. *Overdraft cover* is the memo's "shortfall cover" (U1). No real bank's name or
  product name is used anywhere.
- **Day 0** is the day the gate in holds and you say start; "week N" counts from it.
  "Proposal" marks a number for you to confirm, "estimate" a guess, "assumption" a
  simulator setting.

## 1. Goal
Show, against simulators, that the bank account's money and risk machinery holds: our books
always match the partner bank's, and card payments are decided in real time without letting
injected fraud through or blocking good payments.

Single metric: on three held-out populations of synthetic customers, the daily
reconciliation finds **100% of 1,800 injected breaks by the next daily run**, and each run
ends with every break closed and **$0.00 unexplained**. It counts only if the other
CONTINUE lines in section 2 hold.

Why this metric. The memo says partner banks became much stricter after a banking
middleware provider failed in 2024. This plan takes one rule from that, as a design choice
and not as a finding about that case: keep our own ledger, and check it against the bank's
records every day, to the cent.

## 2. Gate in / gate out
- **Gate in** (all must be true):
  1. Stage C's review gives overdraft cover a CONTINUE
     ([stage-c-micro-advances.md](stage-c-micro-advances.md), section 2, "How this gates
     Stage D"). This is the plans index's gate, "simulated advance economics work"
     ([README.md](README.md)). The earned-wage advance's verdict does not gate Stage D.
  2. A default model (the gradient-boosted model, or the logistic model under U8), not the
     rules, set cover's limits in that evaluation and passed its release checks.
  3. Stage C's simulator card, model cards and limitation statement are current.
  4. The readiness rows below hold (proposed here; decision 2).

| Must exist and pass its tests at gate in | Built by | State on 2026-12-08 |
|---|---|---|
| The ledger; `RailClient` and the mock rail; `IdentityClient` and the simulated identity provider; the entitlement store and the guardrail (U7); cover's default model and limit policy; decision records; the review queue; the `simulate` command; the tag `sim-v1` | Stage C, steps 6–15, 19–21 and 24 | Not built |
| `services/api/`, `services/pipeline/`, `services/simulator/`, the web app with sign-in, the event store, the day-at-a-time world and the truth tables | Stage B | Not built. `services/demo` on `main` is the only service |
| A second reviewer on ledger and payments paths | Stage C, decision 11 | Not named |

Nothing is built before day 0 except step 1, which is a document.

- **Kill / continue:** one review, **14 weeks after day 0** (estimate). Earliest date, if
  every stage passes at its first review: **2027-09-14** (Stage C's earliest review is
  2027-06-08). The real date is written here on day 0 (decision 4). The review may be held
  earlier if every line has a result, never later. The memo puts the bank account 12+ months
  out and gives a partnership 6–12 months. With mocks there is no partnership to wait for,
  so the date follows Stage C's review.

**How the test is run.** Fixed now, so the result cannot be bent later:

1. **Frozen simulators.** The simulators and the mocks' settings (7.1) are tagged `sim-v2`
   before any scorer code is written. A later change needs a new version, your sign-off and
   a rerun of its checks. Gate numbers may change in writing until that freeze, not after.
2. **A test that can fail.** Four checks must hold at the freeze, or the simulators are too
   easy or too hard. Rules alone stop 20–60% of fraud dollars, so they miss line 2. A
   reference scorer trained on the truth's labels clears line 2 (step 33). With every
   control off, each attack succeeds in 90% or more of attempts. A reconciliation that
   compares totals only misses every `offsetting_pair` and `layers_disagree` break.
3. **Frozen candidate, held-out customers.** Rules, models, cut-offs, limits and
   reconciliation code are tagged `stage-d-rc1` at the launch check (step 46). Only then do
   you pick the gate seeds (ML-S15): three populations of 5,000, each run for 270 simulated
   days, 90 of history on a linked account and 180 with our account. One population is
   about 1.85 million authorizations (estimate: 5,000 × 180 days × 2.06 card payments a
   day). Nothing is retrained during the evaluation.
4. **Two runs per population:** the same seed with the break injector on, and off. Line 1
   is read on the run with breaks, lines 13 and 14 on both, and the other held-out lines on
   the run without. A stop set by an injected break also stops an attacker or a good
   payment, and would bend those rates. Both runs' attack results are printed, and a gap
   wider than the interval is flagged.
5. **Sealed pack.** Four attack variants and two kinds of break, written by an agent that
   writes no scorer, ledger or reconciliation code, on a branch opened once at the review
   (ML-S15, level 6). Its rules are public from day 0: attack variants use only the events
   the existing attacks use, outside the ranges seen in training; break kinds change only
   what the mock partner's records say.
6. **Two columns, and counts with rates** (ML-S14, ML-S18). Every result is reported on the
   labels the system could see, with unmatured outcomes censored (M3), and on the truth.
   Gate lines are read on the truth; models are chosen and tuned on the first column only.
   At least 400 events stand behind every gated rate, pooled over the three populations;
   under 100, a rate cannot pass or fail a line. Every rate carries its count, its dataset
   id (ML-S13) and a 95% interval, resampled by the independent unit: the customer, the
   attack episode or the ring. A line with no result counts as not passed.

**Launch criteria.** "Launch" means switching on the hosted synthetic bank: a live cohort of
500 synthetic customers on the real clock, as Stage B runs its live cohort. Every row must
pass at the launch check (step 46), by week 11, or the soak cannot finish.

| # | Launch criterion | Passes when (proposals) |
|---|---|---|
| 1 | Customer flows | All 11 flows in section 4 pass end to end against the mocks, in CI |
| 2 | Reconciliation | On 500 customers × 30 simulated days: 30 of 30 daily runs complete; 50 of 50 injected breaks (5 of each known kind) are found by the next run and closed at the end |
| 3 | Ledger | Invariants hold on every entry. Updates and deletes are refused. The backing rule holds on all 30 days. The hot store equals the ledger for 100% of customers once the decision log has drained |
| 4 | Simulators | Tagged `sim-v2`, with the simulator card approved by you and the four can-fail checks passed |
| 5 | Hot path (R1–R3) | p99 at or under 50 ms at 1,000 authorizations a second for 10 minutes, each step inside its budget (7.2). 0 duplicate retries counted. Online counters equal the batch job on one simulated day: 100% (ML-D1) |
| 6 | Fallback (R4–R6) | With each feature group timed out, the hot store down and the model down, every answer arrives within 50 ms from the right rung, with its flags set. 0 retries. Breakers reopen at spread-out times |
| 7 | Exploration and policy evaluation (R7) | Exploration stays inside its caps. The doubly robust estimate is the gated one: over 20 seeds its 95% interval holds the true value at least 18 times (`cross-ml-platform.md`, truth checks), and it ranks 3 candidate policies in their true order. The two IPS estimates are printed beside it |
| 8 | Training hygiene (M2–M4) | No resampling step in the training code. A planted pipeline that counts unmatured chargebacks as good is caught. Logged vectors equal their point-in-time rebuild for 100% of sampled decisions |
| 9 | Scorers | Each has passed its release checks (7.2, 7.3) and the rollout drill (O7). Or it stays in shadow with the rules acting, and the launch report says so |
| 10 | Disputes and review | 24 disputes (4 of each kind) reach an outcome inside every time limit. The queue hides the model score and reports agreement (O6) |
| 11 | Guards | 0 card-number-like values in the database, logs and repo. 0 data-guard hits. The banner on 100% of screens and messages. The truth-loader and mock-bank import tests pass. Start-up refuses a missing or default secret, and any host that is not a mock or a sandbox |
| 12 | Recovery | Balances rebuilt from the nightly export match the ledger to the cent. After a crash under load, every approval the mock processor recorded has a decision record and a ledger hold, or is opened as a break by the next run: 0 silently missing |
| 13 | Records | 1 in 1,000 decisions, and never fewer than 1,000 in a run, rebuild to the same score and action: 100% (CO-C7 asks for sampling by rate at this volume). 100 of 100 sampled staff actions are in the audit record |
| 14 | Run time | 500 events a second or more on the fast clock. The review's six runs (about 26 million events) then take about 14 hours on one machine (run budget, 7.1) |

**Kill / continue lines.** All are read on the frozen candidate; all but lines 3 and 10 on
the held-out populations.

| # | Measure | CONTINUE (all must hold) | KILL (any one) |
|---|---|---|---|
| 1 | **Reconciliation**, on the run with breaks: 600 per population, 50 of each of the 10 known and 2 sealed kinds (appendix, A2) | In each population: 100% found by the next daily run. The cause named right for 95% or more of breaks of the known kinds. 6 false breaks at most (1 per 30 simulated days). 180 of 180 daily runs complete. At the end, every break closed and $0.00 unexplained | Under 95% found in any population |
| 2 | **Scorer: catch** (M1). At the frozen cut-offs, in each population, sealed variants included | False declines: 3 or fewer per 1,000 good authorizations. Step-ups: 15 or fewer per 1,000. Dollar-weighted recall: 70% or more, and 10 points or more above each baseline. Recall of fraud authorizations: above each baseline by more than the interval. PR-AUC: above the request-fields baseline's by more than the interval; rules alone give no probability, so they have no PR-AUC (`cross-fraud-and-risk.md`, "When to build"). Predicted fraud dollars within 20% of actual | Dollar-weighted recall no higher than the best baseline's; or false declines over 10 per 1,000 |
| 3 | **Scorer: speed** (R1, R8), on the load replay | p99 at or under 50 ms at 1,000 and at 10,000 authorizations a second, 10 minutes each (600,000 and 6 million authorizations), with bursts and duplicate retries in the file. Each step inside its budget. Still at or under 50 ms with one dependency slowed (R6) | p99 over 100 ms at 1,000 a second |
| 4 | **Card testing** (F8; 450 bursts pooled) | A step-up or decline by the 5th attempt in 90% or more of bursts. 0 duplicate retries counted | None: a miss is in between |
| 5 | **Takeovers** (F10; 450 pooled) | 80% or more stopped before money leaves | Under 50% |
| 6 | **Rings and mules** (F12, F13; 600 accounts pooled: 450 in 36 rings, and 150 mules; resampled by ring, a mule counting as a ring of one; rings alone if decision 5 leaves mules out) | 80% or more of the accounts flagged before their first cash-out. 1% or fewer of honest accounts flagged | Under 50% |
| 7 | **Fake payroll** (F11; 450 accounts pooled) | 80% or more of the accounts get no early pay and no cover: Stage C's bar for its F6, whose fakes are tuned so that 5–50% pass the payroll checks | None: a miss is in between |
| 8 | **Scam payments** (F14; 450 pooled; only if decision 5 adds the attack) | 70% or more of scam dollars held or blocked. 20 or fewer good P2P payments held per 1,000 | None: a miss is in between |
| 9 | **Disputes:** 300 or more per population. Those opened in the last 45 simulated days are not counted (M3) | 100% of steps inside the time limits (section 4). Every ledger effect is a reversal. Provisional credits net to $0.00 against outcomes. Outcomes match the truth at 88% or better: the analysts' base accuracy less 2 points | Under 95% of steps inside the limits |
| 10 | **Uptime**, on the soak: 14 real days, 500 customers on the hosted stack, one probe authorization a minute (20,160 probes), outage drills included | 99.9% or more of probes answered before the network simulator's deadline (20 misses at most). p99 at or under 50 ms over all soak authorizations. 14 of 14 daily reconciliations done within 2 hours of the partner's file | Under 99.0% (more than 201 misses) |
| 11 | **Credit guardrail: cover** | Cover unpaid at 30 days ÷ cover drawn: 4% or less (Stage C's line). Approval-rate ratio across groups (G7): 0.80 or more, with the planted-bias candidate blocked (CO-C4). 0 breaches of a cover limit or an early-pay cap | Cover loss over 8% (Stage C's line); or any breach of a limit or a cap |
| 12 | **Forecast guardrail** on our own account data (7.5) | The memo's bar: 60% or more of shortfalls caught 7 days ahead, with 1 false alarm per user per month at most | Under 50% caught; or over 2 false alarms per user per month |
| 13 | **Account opening** | 0 accounts opened on a failed or unclear check. 100% of planted watchlist matches stopped | None: a miss is a defect |
| 14 | **Ledger and records** | 0 double posts and 0 lost events with failures injected. Ledger invariants hold on every entry. Sampled decisions rebuild 100% the same (launch criterion 13) | None: a miss is a defect |
| 15 | **Early pay** (F17, and honest pay) | Early pay not recovered in 30 days ÷ early pay credited: 0.2% or less. Honest announced pay deposits to customers at cold-start stage 2: 80% or more get an early credit, counted by deposit, and 50% or more of the credited deposits' dollars arrive early (section 5) | None: a miss is in between |

- **CONTINUE:** Stage D is done. The memo plans no stage after the bank account. The hosted
  synthetic bank stays on or is switched off (decision 16).
- **KILL:** the hosted synthetic bank is switched off that day. The code stays on a tag and
  the reports stay. Stages A–C keep running. A decision record names the failed line and
  where the fault is: the rules, a model, the ledger and reconciliation, or the simulators'
  assumptions. Nothing is rebuilt without a new memo.
- **In between:** one 4-week retry (earliest review 2027-10-12). Rules, models and code may
  change. The retry is judged on a new sealed pack and new gate seeds. A second in-between
  result is a KILL.
- **A defect** (lines 13 and 14) is fixed in a PR you review, and the evaluation is rerun
  with models, cut-offs and limits frozen. It does not use up the retry.

Notes on line 2. Its cut-offs are fitted to 2 false declines and 10 step-ups per 1,000
(7.2), so 3 and 15 leave headroom. The rules alone are read at their own false-decline rate
and give no PR-AUC; the rules plus the request-fields model are read at the scorer's rate.
Recall by count has no fixed bar: about 18% of fraud authorizations, a burst's first 4
attempts and F9's first purchase, can hardly be caught. The lines most likely to fail are
dollar-weighted recall against the baselines, scam dollars and the run at 10,000 a second.

## 3. Scope
- **In:**
  - Account opening against a mock KYC service: an identity check and a watchlist screen.
  - A deposit account at a mock partner bank, and a debit card issued as tokens through a
    mock card processor. A card-network simulator sends every authorization.
  - Money in and out: pay deposits, pulls from the linked account, transfers out, and P2P
    payments between Shortfall customers.
  - Overdraft cover built from Stage C's model (memo), and early direct deposit.
  - A real-time authorization scorer (R1–R8) and a P2P scorer, both behind rules (memo).
  - Daily reconciliation with injected breaks; disputes; a review queue worked by simulated
    analysts; support cases; an audit record; the forecast on our own account data.
  - The simulators and mocks that stand in for the outside world (requirements, section
    7), a hosted synthetic bank on the real clock, and gate runs on a fast clock.
- **Out (explicitly):**

| Out of Stage D | Picked up by |
|---|---|
| Real customers, accounts, cards, deposits or dollars; production keys or hosts | Nobody: there are none, ever (decision 0003) |
| Partner-bank due diligence, a compliance officer, a BSA/AML program, licensing and hires | Nobody. Out of scope: there are no real customers (decision 0003) |
| A bought fraud score | Not planned: a departure from the memo (section 9) |
| Cover for bills pulled by a payee | Not planned, as in Stage C's Out table. U1 triggers cover on card payments only (decision 10) |
| Credit cards, savings, joint accounts, cash, cheques, wires, payments abroad, bill pay to typed-in payees, phone wallets, P2P to people outside Shortfall | Not planned |
| Changes to the earned-wage advance | Stage C. It continues or stops on its own verdict |
| Risk-based pricing; interest or late fees; a fee for a declined payment | Never. The memo: a flat fee shown upfront, never compounding; the model sets the limit, not the price. No late fee is Stage C's rule (its decision 9) |
| An LLM that decides, acts on an account or states a figure it was not given | Never (memo) |
| Sequence models as the decision maker; production scale | Not required (requirements, "Not required"). The load test stands in for scale (R8) |
| Splitting ledger and payments into their own repository | Reviewed at the exit review (decision 15) |

- **Limitations:**
  - Demand, retention, real unit economics, real fraud and a real partner bank's approval
    cannot be tested. None is a gate (decision 0003).
  - The scorers and the cover model learn the simulators' assumptions. Held-out seeds, an
    attack left out of training, the sealed pack and the range runs (7.1) bound this. They
    do not remove it. The attacks and the mock's failures are the ones we wrote.
  - Every report carries the two fixed limitation sentences: ML-S17's ("It says nothing
    about real people") and `cross-fraud-and-risk.md`'s ("Real-world performance is
    untested").

## 4. Product
The customers are scripts that drive the same screens and endpoints a person would use
(Stage B's scripted customers): 500 in the live cohort, and 2,500 to 20,000 per run on the
fast clock. You and people you invite can "view as" any of them, read-only. Staff are
simulated analysts, 3 per 5,000 customers (assumption); you can open the staff console.

Every screen, statement, card image and message carries the banner "Demo — fake customers,
fake money, not a real bank." No screen says Shortfall is a bank, holds deposits, is insured
or has a partner bank (CO-D3). Messages go to the in-app inbox and the recorded outbox;
nothing is sent by email, SMS or push (CO-B8).

| # | Flow | What the customer sees and does |
|---|---|---|
| 1 | Open an account | "Open a Shortfall account". The customer confirms a made-up identity; nothing is typed in. Result: opened, "we need to look at this", or "we can't open an account" with fixed reasons |
| 2 | Get a card | A card image marked "test", with a label and never a number. Freeze and unfreeze buttons |
| 3 | Add money | "Move money in" from the linked account: an amount, then "available to send out in 3 days". "Switch my pay" shows a made-up account label to give an employer |
| 4 | Spend | Approved: the balance drops at once. Step-up: "Is this you? $182.40 at Northside Electronics. Enter the code we sent to your inbox." Declined: "Declined: $64.10 at Corner Market. Balance $41.22. Cover is off." |
| 5 | Get paid early | "Your $612.00 pay from Metro Logistics arrives Friday. It is in your account now." |
| 6 | See the forecast | Stage B's home screen, with holds, announced pay and cover in the balance line. LLM text explains computed numbers only |
| 7 | Use overdraft cover | Opt in once: the limit, the fee and the repayment rule are shown first. After use: "Covered: $23.90 of your $25. The fee is $1.50. Both are repaid from your next deposit." A refusal or a lower limit shows its reasons in fixed text (CO-C2) |
| 8 | Send money (P2P) | Pick a Shortfall customer and an amount. A first payment over $100 to a new payee shows a warning and waits 4 hours |
| 9 | Report a problem | Six kinds: a card payment I did not make; a transfer or P2P payment I did not make; wrong amount; charged twice; goods never arrived; I was tricked into sending money. "Not me" freezes the card or blocks the payee at once |
| 10 | Get help | A case, with fixed replies for the common questions: where is my deposit, why was I declined, how does cover work |
| 11 | Close the account | Open holds and disputes finish first. Then the balance moves to the linked account and the card closes |

What runs behind each flow is in section 5.

- **Dispute time limits** (proposals; decision 12), in simulated time: recorded the same
  day, with the card frozen or the payee blocked if "not me"; a provisional credit by day
  10; decided, and the ledger corrected, by day 45. These are our own settings for a
  simulated process, not a statement of what any regulation requires.
- **Fixed wording.** Decline reasons, cover refusals, dispute outcomes and fraud holds use
  fixed text; the LLM never writes them (CO-B4, CO-C2). A fraud hold never says which
  signal fired.
- **Staff console** (extends Stage C's ops view and review queue): reconciliation status
  and the break queue; disputes with their timers; support cases; kill switches; audit
  search. Staff cannot post a ledger entry by hand: a correction is a reversal made
  through a recorded action. Support is measured as plumbing only: every case gets a reply.

## 5. Architecture
**Folders and build order** (layout from
[decision 0001](../decisions/0001-repository-layout.md)). Each part needs the one above it.
What Stages B and C leave behind is in section 2's readiness table.

| Order | Folder | Stage D adds | Steps |
|---|---|---|---|
| 1 | `ml/src/shortfall_ml/sim/` | To Stage C's world (`sim-v1`): the card network, attacks F8–F17, card labels, honest use of the account and analysts for the new case kinds (next table) | 3–6 |
| 2 | `services/simulator/` | The mock partner bank with its break injector, the mock card processor, the watchlist and the load replayer (next table) | 7–10, 24 |
| 3 | `services/ledger/` | Customer deposit accounts; holds; the backing rule; the daily reconciliation against partner records; the nightly balance export | 12, 14, 15 |
| 4 | `services/audit/` | Authorization decision records; staff actions; switch changes | 16 |
| 5 | `services/onboarding/` | Account opening: application, identity check, watchlist screen, review path | 17 |
| 6 | `services/payments/` | `PartnerBankClient`; deposits; pulls; transfers; P2P; early pay; disputes | 13, 18, 19, 26, 28 |
| 7 | `services/cards/`, new: the one `services/` folder of decision 0001 still to come | `ProcessorClient`; card tokens and states; the authorization hot path; reservation and settlement; the risk rules; the cover draw | 20–23, 25, 27 |
| 8 | `services/pipeline/` | `simulate` grown to the bank; the event stream; long-window counters; the link job; feature tables | 11, 32 |
| 9 | `services/api/` | Account, card, P2P, dispute and help screens; the staff console | 29–31 |
| 10 | `ml/src/shortfall_ml/fraud/`, `ml/src/shortfall_ml/eval/`, `ml/model_cards/` | Scorer features, models, policy and exploration; the reference scorer; the Stage D evaluation; cards | 33, 36–42, 45–47 |
| — | `infra/`, `docs/compliance/` | The hot store; roles for the new tables; sandbox rows in `vendors.md`, if any | 2, 43, 44 |

The ledger comes before anything that moves money, audit before any decision, onboarding
before an account, and payments before cards, because a card spends a balance. The scorers
come last: they need the events the rest produce (memo: "trained once there is volume and
chargeback labels").

**Simulators and mocks.** Requirements section 7, row by row (`sim/` is
`ml/src/shortfall_ml/sim/`):

| Real-world part | Stand-in | Lives in | Step |
|---|---|---|---|
| Card network | Card-network simulator (ML-S11): authorization requests to the second, with amount, merchant category, card-present or online, device and merchant (G1); duplicate retries with one trace id (G2); timeouts; network fraud alerts. Its stand-in rule answers after 100 ms without ours (assumption) | `sim/` | 3 |
| Attackers | Attacks F8–F17 (ML-S8; section 9). Fraud is 0.3% of authorizations in the base mix (G4) | `sim/` | 4 |
| Chargebacks, disputes, returns | Label simulator (ML-S7): each outcome has the time it happened and the time it arrives. Chargebacks take 15–45 days (G5) | `sim/` | 5 |
| What would have happened otherwise | For every authorization: fraud or not, had it been approved. For every step-up: whether the customer would have passed (ML-S6; G6) | Truth tables | 5 |
| Members; human reviewers | Honest customers' use of the account (7.1). Simulated analysts (ML-S9), now also on authorization alerts, disputes and identity reviews | `sim/` | 6 |
| Partner bank | Mock partner bank (ML-S10): Stage C's mock rail grown into two sets of books. A **bank layer** holds one pooled account for all customers' money and one for our own. A **platform layer** holds one balance per customer. It sends events and daily files, and announces deposits | `services/simulator/` | 7, 8 |
| Card processor | Mock card processor: issues tokens, passes the network simulator's requests to our endpoint, sends settlement files, refunds and chargeback messages, and keeps its own records | `services/simulator/` | 9 |
| KYC | Mock KYC service: Stage C's simulated identity provider, plus a made-up watchlist with planted matches | `services/simulator/` | 10 |
| Load | Load replayer (ML-S12): a recorded authorization file replayed at 1,000 and 10,000 per second (R8) | `services/simulator/` | 24 |

Payroll detail on deposits (ML-S4; G8) and the group attribute (ML-S5; G7) come from Stages
B and C unchanged. Three rules keep the stand-ins honest:

1. **The mock partner bank keeps its own books.** It never imports `services/ledger`; a CI
   test fails if it does. The agent that writes it writes none of the ledger or the
   reconciliation (steps 7–8 against steps 12–14).
2. **Three interfaces, no production mode.** Our services reach the outside world only
   through `PartnerBankClient` (Stage C's `RailClient`, grown), `ProcessorClient` and Stage
   C's `IdentityClient`. Each has one full implementation, the mock. Start-up refuses any
   host or key that is not on the list of mock and sandbox hosts (CO-B5).
3. **Truth stays apart.** The truth tables sit in the `sim` schema, which product and
   modelling code cannot read (ML-S14).

**Data flow.**

```
ml/sim world: customers, merchants, attackers, one clock --> truth tables (schema sim),
   |                                                         read only by evaluation jobs
   v
services/simulator: mocks that never import our services
   card-network simulator -> mock processor     mock partner bank     mock KYC service
        |  authorization, 100 ms deadline         |  events, files      ^  checks
        v                                         v                     |
   services/cards: hot path, 50 ms           services/payments     services/onboarding
   rules -> lookups -> model -> policy       deposits, transfers,  account opening
   -> reserve money + decision log           P2P, early pay, disputes
        |  hold posted within 1 second            |
        +-------------------+---------------------+
                            v
   services/ledger: double-entry, append-only
        |  once per simulated day: reconciliation against partner and processor files
        v
   breaks -> stops -> staff console (services/api)
   every decision and staff action -> services/audit
   every event -> services/pipeline -> features -> training and evaluation (ml/)
               -> registry -> staged rollout
```

**Ledger.** `services/ledger` stays the source of truth (decision 0001, rule 3):
double-entry, append-only, corrections by reversal, integer cents. Stage C's accounts stay,
`cover_owed` and `losses` among them. Stage D adds nine.

- **Customers' money:** `pool_cash`, the pooled account at the mock partner bank;
  `customer_deposits` and `card_holds`, one of each per customer; `card_settlement_due`;
  `transfers_out_pending`; and `suspense`, for bank items we cannot match yet.
- **Our own money out with customers:** `early_pay_due`, `dispute_provisional` and
  `overdrawn`. Cover, early pay and provisional credits are paid from our own `cash`, never
  from other customers' money. Write-offs go to `losses`, with a cause on each line.
- **The backing rule.** At the end of each simulated day: `pool_cash` =
  `customer_deposits` + `card_holds` + `card_settlement_due` + `transfers_out_pending` +
  `suspense`, to the cent. A daily transfer moves the net amount between our own account
  and the pool.
- **The hot store is a cache; the ledger is the truth.** The hot store holds each
  customer's available money, cover entitlement and burst counters, so the hot path can
  answer in time. Credits post to the ledger first, then raise the hot-store balance. A
  card approval reserves in the hot store first; the hold then posts to the ledger from the
  decision log, exactly once per trace id, within 1 second (target). A daily
  reconciliation starts only after the log has drained.
- The posting for each event is written into step 1's decision record and tested in step
  12.

**Daily reconciliation.** Eight checks, once per simulated day, after the partner's and the
processor's files arrive:

| # | Check | Compares |
|---|---|---|
| 1 | The ledger with itself | Every entry balances. No customer balance is below $0 unless `overdrawn` holds it |
| 2 | Pool | `pool_cash` against the pooled account in the bank layer's file |
| 3 | Backing | The backing rule |
| 4 | Per customer | `customer_deposits` + `card_holds` against the platform layer's balance, for every customer |
| 5 | Per transaction | Every event in the partner's and the processor's files against exactly one ledger entry, by event id and amount, and the reverse |
| 6 | The partner with itself | The platform layer's customer balances, summed, against the bank layer's pooled account |
| 7 | Our own money | `cash` against our own account in the bank layer |
| 8 | Hot store | Available money in the hot store against the ledger, for every customer |

The injector knows 10 kinds of break (appendix, A2), from an event that never reaches us to
two errors on different customers that cancel in the total. The sealed pack adds 2. Three
words carry the single metric:

| Word | Meaning, here and in section 2 |
|---|---|
| Found | The next daily run writes a break record on the right account, transaction or check, with the amount and a cause: one of the 10 names, or `unknown`. Rules name the cause, not a model |
| Explained | The record has a named cause and lists the events that account for the whole difference. An `unknown` break is not explained |
| Closed | The difference is back to $0.00, through our correcting entry or the partner's corrected file. Nothing is edited |

- **Stops (FR-D7).** A difference on one account stops money out of that account until it
  is explained; its amount then stays held until the break closes. A pool, backing or layer
  difference stops account opening and all money out until it is explained.
- **The injector** (assumptions) stops 10 simulated days before a run ends: days 1–170 of
  180. Its partner corrects each break 1–5 simulated days later: the missing event arrives,
  the duplicate is reversed, the file is sent again. So every break can close in the run.
- Every night the ledger exports each customer's balance to a file outside the database. A
  drill rebuilds every balance from it (launch criterion 12).

**Early direct deposit** (proposals; decision 11). Early pay is credit (FR-D5), so it has
its own loss line.

1. The mock partner bank announces a pay deposit 2 days before it settles (assumption).
2. It is eligible only if all of these hold. The payer passed the payroll checks (U5). The
   customer is at cold-start stage 2: two or more pay deposits into our account, cadence
   confirmed (C1). No fraud hold is open. No cover is unpaid past 30 days.
3. Credited now: the first $1,000 of the deposit if Stage C's cover model puts the customer
   in its lower-risk half (cut at the training customers' median), half of that otherwise.
   The rest arrives on the pay date. The memo builds cover from that model; using it here
   too is this plan's proposal.
4. Total out at once, over all customers: at most $300 times the number of customers in
   the run. That is $1,500,000 per 5,000 customers, and $150,000 for the live cohort of 500.
5. When the pay settles it clears `early_pay_due` first. If it has not settled 2 days after
   its date, or is reversed, the credit is taken back from the balance. Any remainder is
   collected from the next deposit with no fee, and written off on day 60.

Why these caps. On the seed-42 set scaled to 5,000 customers, pay deposits come to about
$375,000 a day and $1.8 million on the largest day; 27% of them are over $1,000, and those
hold 56% of pay dollars. Under the $1,000 cap, 80% of pay dollars can arrive early at most
(about 60% with half the customers on the half credit), and about $1.3 million at most is
out at once. So line 15 counts deposits, and one over $1,000 counts as paid early when its
first $1,000 is. The total cap only guards against a bug.

**Overdraft cover** (proposals; decision 10). Stage C's product on Stage C's rules, moved
inside the account: limits of $25–100 in $25 steps from $25, the ladder (U3), its block
list, and its fee assumption of $1.50 for each $25 drawn or part of it, the same for
everyone and shown before opt-in (its decisions 2 and 7). What the account changes:

1. **The trigger.** Our hot path makes the call that Stage C's synthetic bank made. Cover
   is drawn only when a card payment would take the balance below $0, and pays only the gap
   (U1). Never for P2P payments, transfers out or bills pulled by a payee.
2. **The entitlement.** Stage C's worker writes it, with its reason codes (U15) and block
   flags. All are mirrored into the hot store, and the reserve step only reads them (U7).
   A missing entitlement, or one over 48 hours old, means no cover, never a default limit.
3. **Repayment.** From the next deposit into the account, with the fee. Unpaid at 30 days
   counts as not repaid; it is written off on day 60. The fee never compounds (memo). No
   late fee and no interest is Stage C's rule (its decision 9). A decline costs nothing.
4. **One place.** One cover episode is open at a time (Stage C's rule), so a customer with
   our account has cover here only. The pricing code cannot import the underwriting code:
   the model sets the limit, not the price (memo).

**Audit.** `services/audit` keeps Stage C's rule: no record, no decision. Each
authorization gets a decision record with the vector as served, the rung, time per step
(ML-D2), versions, the score, the action and its probability. Staff actions and switch
changes are recorded too. The database refuses updates and deletes.

**Vendors.** Decision 0003: sandbox mode at most, or a simulator. No vendor is named until
its sandbox terms have been read (CO-D1).

| Need | Choice (proposal) | Why | Fallback |
|---|---|---|---|
| Partner bank | Our own mock partner bank | No real account exists. We control the failures and know the truth | A banking-as-a-service provider's sandbox behind `PartnerBankClient`. Access, terms and price are open (decision 6) |
| Card processor and network | Our own mock processor and card-network simulator | The same. G1 and G2 need events we shape | A card processor's sandbox behind `ProcessorClient`. The memo names none (open) |
| KYC and watchlist | Our own mock KYC service | No real identity exists | An identity-verification vendor's sandbox behind `IdentityClient`, with its documented test identities only (CO-C8) |
| Fraud score | None bought: a departure from the memo (section 9) | No real vendor is in the loop (requirements, section 7) | Rules only |
| Hot store | An in-memory key-value store that runs a script as one atomic step, such as Redis or Valkey (decision 8) | R3 needs read-and-increment in one step | Counters in each worker's memory, with authorizations routed by card |
| Database, hosting, LLM | Postgres, Stage B's host (its decision 7: Railway) and Stage B's LLM provider (its decision 8) | They carry over, with the image and the secret handling. No new LLM use | Any container host; templates in place of the LLM |

**Repository split** (decision 15). Decision 0001 revisits splitting `services/ledger/` and
`services/payments/` into their own repository "if a compliance audit or a much larger team
calls for it". With no partner and no customers, neither can happen as written. Proposal:
revisit at the exit review (step 50), or earlier if more than 5 people or agents merge
changes under those folders or `services/cards/` in one week, or a sandbox's terms ask for
it. Until then a CI check keeps the three folders free of imports from other services,
except through their interfaces.

**Relation to the demo.** `services/demo` stays a showpiece
([demo-on-railway.md](demo-on-railway.md)); Stage D builds nothing in it (decision 16).

## 6. Data
**Sources.** All synthetic: the simulators and mocks in section 5, scripted customers'
actions, and what the system computes. If decision 6 adds a sandbox, that vendor's own test
data too.

**Schema changes.** Each table has one owning service, and money is integer cents. The
column lists go into step 1's decision record. New tables:

- `services/ledger`: `holds`, `recon_runs`, `recon_breaks`, `balance_exports`.
- `services/payments`: `partner_events` (insert-only, keyed by the partner's event id, so a
  repeat is ignored), `deposits`, `announced_deposits`, `transfers`, `p2p_payments`,
  `payees`, `disputes`, `dispute_steps`.
- `services/cards`: `cards`, `card_authorizations` (keyed by the network trace id),
  `card_settlements`. The names keep them apart from Stage C's repayment consents. No
  column for a card number, an expiry date or a security code exists (decision 0001, rule
  1).
- `services/onboarding`: `applications`, `watchlist_screens`.
- `services/audit`: `authorization_decisions`, `staff_actions`, `switch_changes`.
- `services/pipeline`: `events`, `entity_features`, `graph_links`, `auth_vectors`.
- `services/api`: `support_cases`.
- Truth, in the `sim` schema: `labels_breaks` (the injected breaks), `labels_identities`
  (each applicant's true status: honest, made-up or a planted watchlist match), and new
  rows in Stage C's truth tables.

Stage C's `entitlements`, `cover_episodes`, `identity_checks` and `review_cases` are
reused, not copied. Devices are random ids. IP addresses come from the range reserved for
documentation, `2001:db8::/32`. Every customer row carries a dataset id (CO-B6).

**Rules.** The shared rules are in `cross-ml-platform.md` (M1–M4). Stage D's part. Point
in time (M4): a chargeback counts in a merchant's or a device's history only from the day
it arrives, and training reads the vectors logged in `auth_vectors`. Label maturity (M3,
ML-D4): a card payment younger than 45 simulated days is censored, not trained on, not
scored and never counted as good; stand-in signals feed monitoring only.

**Labels collected.**

| Label | How it is collected | Known when | Used for |
|---|---|---|---|
| Chargeback on a card payment | The label simulator, through the mock processor | 15–45 simulated days after the payment (G5) | Scorer training and scoring |
| Stand-in signals: failed step-up, card freeze, dispute opened, returned payment, network fraud alert | The app and the mocks | Minutes to days | Monitoring only |
| Dispute outcome: third-party fraud, scam, false dispute, merchant error, not fraud | Simulated analysts in the review queue | When decided, by day 45 | Scorer training; dispute counts |
| Step-up result: passed, failed, abandoned | The app | Minutes | Cut-off tuning; friction counts |
| Explored approvals, with the probability of the action | Decision records | With the chargeback | Policy evaluation (R7) |
| Cover drawn and repaid or not; early pay arrived, late or taken back | The ledger and partner events | Day 30 for cover; the pay date plus 2 days for early pay | Cover retrain; the early-pay rule; loss curves (O5) |
| Loss type: credit, first-party fraud, third-party fraud, unknown | Rules and simulated analysts (`cross-fraud-and-risk.md`, Labels) | At the outcome or the write-off | Loss reporting |
| Shortfall within 7 and 14 days | Ledger balances, and declines for lack of money | D+7, D+14 | Forecast training and scoring |
| Break: kind, cause, days until explained and until closed | The reconciliation | Daily | Line 1 |
| Truth: attacker and episode ids; the outcome of every authorization had it been approved; whether the customer would have passed a step-up; true identity status; injected breaks; the group attribute | The simulators write the truth tables as events happen | At once | Evaluation only. Product and modelling code never read it |

**Retention and deletion.** There is no personal data. Any run can be rebuilt from the
simulator version, its settings and a seed (ML-S13), so fast-clock runs are deleted once
their report is written. The live cohort's ledger and records are kept while the hosted
bank runs; logs for 30 days (Stage B's proposal). Closing an account removes access; ledger
and audit rows stay, because they are append-only. No data file enters git, and
`scripts/check_no_data.py` stays on.

## 7. AI/ML
Shared machinery (features, registry, evaluation rules, monitoring) is in
`cross-ml-platform.md` and is not repeated. Stage D turns on ML-S11, ML-S12, ML-D1 to
ML-D6, O1 at the minute cadence and O7 in full.

**This plan owns the hot-path text** (7.2): the latency budget, the policy, the ladder's
rungs, exploration and the load test. `cross-fraud-and-risk.md` owns the threat table and
the replay tests for R3–R6; `cross-ml-platform.md` owns ML-D1 to ML-D6. Both point here
for the rest.

| Id | What (design in 7.2) | Built in step | Checked by |
|---|---|---|---|
| R1 | A latency budget per step | 21, 22 | Launch criterion 5; line 3 |
| R2 | Rules, parallel lookups, the model, a policy on expected loss | 21, 25, 38 | Launch criteria 5 and 9; line 2 |
| R3 | Atomic, de-duplicated burst counters | 23, 32 | Launch criterion 5; line 4 |
| R4 | The fallback ladder | 25, 37, 38 | Launch criterion 6 |
| R5 | Missing-value flags and masked feature groups | 37 | Launch criterion 6; release check 4 |
| R6 | No retries, deadlines, jittered breakers, a local cache | 21 | Launch criterion 6; line 3 |
| R7 | Capped exploration and policy evaluation | 39 | Launch criterion 7 |
| R8 | Load replay at 1,000 and 10,000 per second | 24, 48 | Line 3 |

**7.1 Simulators and their assumptions**

Section 5 says what each simulator emits (G1–G8). Every base value below is an assumption
for you to approve (decision 5), and none is reported alone: the last column says how its
range is run.

| Assumption | Base value | Range | Run as |
|---|---|---|---|
| *Honest customers* | | | |
| Card payments per customer per day | 2.06, measured on the seed-42 set. Every everyday purchase from our account goes on the card | — | — |
| Share of card payments made online | 35% | 20–50% | World |
| Customers with pay who switch it to our account | 60%, in their first 30 days | 30–90% | World |
| P2P payments per customer per day | 0.1. One in 12 is a first payment over $100 to a new payee | 0.03–0.3 | World |
| Opts in to overdraft cover | 80% (Stage C's value) | 50–100% | World |
| An honest change of device or password | 2% per customer-month (Stage C's value) | 0–5% | World |
| Honest customers who share a device | 3% (Stage C's value) | 0–10% | World |
| An honest customer completes a step-up | 95% | 85–99% | World |
| Merchant errors that lead to a dispute | 0.02% of good card payments | — | — |
| *Attackers and labels* | | | |
| Fraud authorizations ÷ all authorizations (G4) | 0.3%, set by the attack mix in section 9, which puts about 8% of accounts in attackers' hands | 0.1–0.5% | World |
| Duplicate retries (G2) | 2% of authorizations, 1–3 repeats each | 0–5% | World |
| An attacker completes a step-up: with stolen card details; after a takeover | 2%; 30% | 0% and 10%; 10% and 60% | World |
| A scam victim cancels after a hold and a warning | 60% | 30–90% | World |
| Chargeback delay (G5) | 15–45 days after the payment | Set by G5 | — |
| Fraud that never leads to a chargeback or a dispute | 20% of fraud authorizations | 10–40% | Labels |
| Simulated analysts (ML-S9) | 3 per 5,000 customers, 60 cases each per simulated day. Stage C's values: 90% accurate; median 4 simulated hours per case; anchoring 10% | Accuracy 70–95%. Anchoring 0–30% | Labels. Queue replay |
| *The mocks* | | | |
| Mock KYC: made-up identities flagged; honest applicants flagged | 70%; 2% (Stage C's values) | 50% and 5%; 90% and 1% | World |
| Settlement | 1–3 days after the authorization. The amount differs from the hold in 5% of payments | — | — |
| A pay deposit is announced | 2 days before it settles | — | — |
| Transport failures (Stage C's values) | Timeouts 0.5%; duplicate deliveries 2%; 2 outages of 6 hours per simulated month | — | — |
| Breaks | 600 per population, each corrected 1–5 days later (section 5) | — | — |

**How the ranges are run** (step 47; reported, never gated):

- **World** (12 rows). The frozen candidate runs once at each end of each range, on fresh
  seeds: 24 runs of 2,500 customers × 180 simulated days. Each report gives every line's
  measure with its count and interval; under 100 events, a count and no rate.
- **Labels** (2 rows). The training log is relabelled at each end, and the authorization
  scorer is retrained and scored on the tuning run: 4 retrains, no new world run. No
  retrained model is released.
- **Queue replay.** Anchoring is replayed on the review queue alone (7.6).

**Run budget** (estimate; decision 3). Events are those that pass through the full stack.

| Runs | Size each | Events | Hours | Step |
|---|---|---|---|---|
| Freeze checks: 2 for the reference scorer, 1 with every control off, 1 with breaks | 10,000 and 5,000 customers × 120 days; 2,500 × 60, twice | 10.0 million | 5.5 | 33, 34 |
| Training, with the rules acting | 20,000 × 180 | 17.1 million | 9.5 | 36 |
| Tuning, with the rules acting | 5,000 × 180 | 4.3 million | 2.4 | 36 |
| The policy run and the rollout drill, on the tuning seeds | 5,000 × 180, twice | 8.6 million | 4.8 | 39, 45 |
| Launch check | 500 × 30 | 0.07 million | 0.04 | 46 |
| 24 range runs | 2,500 × 180 | 51.3 million | 28.5 | 47 |
| Held-out: 3 with breaks, 3 without | 5,000 × 180 | 25.7 million | 14.3 | 50 |
| **Total** | | **about 117 million** | **about 65** | |

Hours are on one machine at 500 events a second (launch criterion 14); step 11 measures
the real rate. The 4.75 events per customer per day is an estimate from the seed-42 set:
2.48 transactions per account per day, with each of the 2.06 card purchases counted twice
(authorization and settlement), plus about 0.2 for P2P payments and announced deposits.
The 90 days of history before an account opens run in the world only and are not counted.
A retry after an in-between result adds 25.7 million events.

**Acceptance checks before the freeze** (ML-S16; step 34):

| # | Check | Passes when |
|---|---|---|
| 1 | Money is conserved | With no break injected, the world, the bank layer and the platform layer agree to the cent on every simulated day |
| 2 | Rarity and reach | Fraud lands inside 0.1–0.5% of authorizations (G4). With every control off, each of F8–F17 succeeds in 90% or more of attempts |
| 3 | The test can fail, and can pass | The four checks in section 2, rule 2. And with every honest payer passed, line 15's shares are reachable under the caps |
| 4 | No tells | A model given only generator artefacts (ids, row order, the fractions of timestamps) cannot tell attack traffic from good: AUC between 0.45 and 0.55. A diagnostic, never a model metric |
| 5 | Repeatable, and truth out of reach | The same seed gives the same run; a paired run differs only where the policy or the break injector differs. The import test and the database-role test pass (ML-S14) |
| 6 | Eye test | You read 20 sampled card statements and 10 attack timelines. Each thing a real statement would not show becomes an issue |

**7.2 Authorization scorer**

| | |
|---|---|
| Purpose | Answer each authorization while the payment waits: approve, step-up or decline (R1) |
| Inputs | The request and six feature groups (below). Never identity data, the group attribute (G7) or anything from the truth tables |
| Method | Rules first. Then a gradient-boosted tree model (LightGBM) gives the probability that the payment is fraud, and a policy on expected loss picks the action (R2). The model is calibrated on a later period than it was trained on. Each looked-up feature group has a missing-value flag and is masked whole in 10% of training rows (R5) |
| Label and maturity | Fraud if a chargeback, or a dispute decided as third-party fraud, arrived within 45 simulated days. Younger rows are censored (M3). Rows the rules declined, or stepped up and lost, have no outcome and are left out: counted neither as fraud nor as good. So the model scores only what the rules let through, in training and in serving |
| Training data (estimate) | The training population runs through the full stack for 180 simulated days with the rules acting and the served vectors logged (M4): about 7.4 million authorizations, about 22,000 of them fraud. About 6,000–7,000 end up labelled: the rules approve about half (a burst is declined from its 5th attempt), three quarters of those have matured (135 days of 180), and 80% are ever reported. Natural class balance, no SMOTE; if good rows are downsampled at rate r, the log-odds are corrected by ln(r) (M2) |
| Baselines it must beat | (1) Rules alone on the same events (`cross-ml-platform.md`, model index). (2) Rules plus the request-fields model, which shows what the looked-up features add |
| Metrics and targets | M1: PR-AUC, recall at the fixed false-decline rate, dollar-weighted recall, expected dollar loss, calibration error. Never accuracy or ROC-AUC. Release checks below; gate targets in section 2 |
| Evaluation design | Train on the training seeds' earlier weeks (20,000 customers); validate on their later weeks. Fit calibration and cut-offs on the tuning seeds (5,000) with the rules acting. Leave one attack out of training in turn (F9, then F10) and test on it. Hold out parameter ranges: bursts of more than 20 attempts; takeovers 3–5 days after payday. Rerun the tuning seeds with the policy acting (the policy run). Gate seeds and the sealed pack once, at the review (ML-S15). Matured rows only (M3); two columns (section 2) |
| Fails safely by | The fallback ladder (R4). Hard caps sit outside the model. One config change, or an open monitoring alert, returns every decision to the rules |

*Latency budget (R1).* Each number is a p99 target for one step. The steps sum to 50 ms.

| Step | Budget | What happens | Waits on |
|---|---|---|---|
| 1. Ingress | 3 ms | Check the processor's signature. Read the trace id. Set the deadline | Nothing outside the process |
| 2. Rules | 2 ms | Card state, block lists, hard caps (R2). A rule can decline or force a step-up | Memory |
| 3. Feature lookup | 15 ms | One call per entity, in parallel, each carrying the deadline: card and customer, device, IP address, merchant, graph links. One atomic hot-store call marks the trace id as seen, increments and reads the burst counters, and reads the money available (R3) | Hot store; feature store; local cache |
| 4. Model | 8 ms | The model, held in memory, scores the row with its missing-value flags (R5). The requirements put a gradient-boosted model at about 1–4 ms | Memory |
| 5. Policy | 2 ms | Expected loss = probability × amount, plus context, picks the action (R2). The exploration draw (R7) | Memory |
| 6. Reserve and record | 10 ms | One atomic hot-store call reserves the money (the balance first, then the cover entitlement) and appends the decision record | Hot store |
| Slack | 10 ms | Network time to the processor; jitter | — |
| **Total** | **50 ms** | | |

Steps 1–5 are R1's five. Step 6 is added here: an approval that has not reserved money is
not an answer, and putting it inside the 50 ms is stricter than R1 asks (decision 8).
Lookups must return by arrival + 20 ms and the reservation by arrival + 40 ms.

| Feature group | Features | Source |
|---|---|---|
| A. Request fields | Amount; merchant category; card-present or online; hour and weekday; whether a device id is present | The request itself |
| B. Burst counters (R3) | Per card, device, merchant and IP address over 10 seconds, 1 minute and 5 minutes: count, dollars, declines; distinct merchants per card | Hot store, read and incremented on the hot path |
| C. Card and customer history | Counts and dollars over 1 hour, 24 hours, 7 days and 30 days; usual amount and merchant categories; account age; days since the last pay deposit; balance band; cold-start stage (C1); time since the last password, device or contact change | Feature store, updated asynchronously |
| D. Device and IP address | Age; number of accounts seen on it; share of its past authorizations declined or charged back | Feature store |
| E. Merchant | Age in our data; decline and chargeback rates; usual amount | Feature store; local cache for the busiest merchants (R6) |
| F. Graph links (memo) | Accounts linked to this one through a shared device, payee or IP address; the share of them labelled fraud; steps to the nearest labelled fraud account, up to 3 | The hourly link job (decision 17) |

*Counters (R3).* One atomic call marks the trace id as seen, increments and reads. A repeat
of a trace id changes no counter and gets the first answer (G2); one that arrives while the
first is still being decided waits for it. Windows are keyed on the authorization's own
timestamp, so the same code runs on the fast clock and on the real one. Groups C–F are
updated asynchronously from the event stream: counters within 60 seconds (target), links
hourly. ML-D1's test allows that lag. The three replay tests are in
`cross-fraud-and-risk.md` (hot-path controls).

*Policy (R2).* Context can only tighten an answer.

| Action | When |
|---|---|
| Decline | Expected loss is at or above the decline cut-off. Or the probability alone is at or above a ceiling, which stops a $2 card test from passing because it is cheap. Or a burst is in progress |
| Step-up | Expected loss is at or above the step-up cut-off. Or the password or the device changed in the last 24 hours |
| Approve | Otherwise, if money or cover is available |

The cut-offs are fitted on tuning customers to 2 false declines and 10 step-ups per 1,000
good authorizations, then frozen (decision 9). A step-up in our simulator: the customer
confirms with a one-time code from the inbox, and the merchant sends the payment again
within 2 minutes as a new authorization marked verified. How a real card network carries a
step-up is not modelled.

*Fallback ladder (R4, R5).*

| Rung | Used when | Decides with |
|---|---|---|
| 1. Full model | The lookups came back in time. Up to 2 of the 5 looked-up groups (B–F) may be missing; each is flagged, never filled with zero | The model and the policy |
| 2. Request-fields model | 3 or more groups are missing, or the feature store's breaker is open | A logistic regression on group A, with cut-offs fitted to the same false-decline rate |
| 3. Rules | The model cannot run, or under 5 ms remain before the deadline | The rules-rung table (appendix, A1): it approves card-present payments of $25 or less, and steps up or declines high-risk online ones |
| 4. Stand-in | Our service does not answer within the network simulator's 100 ms | The simulator's stand-in rule: approve card-present payments of $25 or less, decline the rest (assumption). We post what it approved when the settlement arrives |

A burst above its limit declines on every rung. If the hot store is down, nothing can be
reserved: only rung 3's "approve" cells at $25 or less apply, and the rest is declined; the
settlement posting and reconciliation check 8 catch what was approved. No rung approves
everything and none declines everything.

*Hot-path rules (R6).* No retries: a call that fails or runs out of time is marked missing,
and a test counts at most one outbound call per dependency per request. Every call carries
the deadline. Each dependency has a circuit breaker: it opens when over 50% of calls in the
last 5 seconds failed or timed out, and tries again after a random 2–6 seconds, so workers
do not all come back at once. Each worker caches the features of the 1,000 busiest
merchants for 60 seconds.

*Exploration and policy evaluation (R7; ML-D5).*

| | |
|---|---|
| Where | Only where the policy's answer is step-up: 5% of those payments are approved instead (decision 9) |
| Caps | $50 a payment at most. $250 of explored approvals per simulated day per 5,000 customers. Never when a rule fired, in a burst, or within 24 hours of a password or device change. Off while any monitoring alert is open |
| Logged | The probability of the action taken, with every decision. In the band it is 0.05 for an approval and 0.95 for a step-up. It is 1.0 where nothing was random, which includes every decision made while a cap had exploration off |
| Estimators | Clipped IPS, self-normalized IPS and a doubly robust estimate, on ML-C8's harness. The clip is 20, which is 1 ÷ 0.05, so it does not bite while the share is 5%. **The doubly robust estimate is the one launch criterion 7 gates**, and the one used to choose between policies. The two IPS figures are printed beside it |
| No support | Where a candidate takes an action the live policy could not have taken, no estimate is given for that part and its share is printed. That means an approval over $50, after a rule fired or with a cap reached, and any step-up or decline of a payment the live policy approves. A candidate with over 10% of its changed decisions there is not compared (proposal); a tighter policy is judged on a policy run of its own |
| Truth check (G6) | On the policy run's log. The 3 candidates of criterion 7 are the frozen policy and two that approve more of the band's payments of $50 or less, until step-ups fall to 8 and to 6 per 1,000: all inside the support. `labels_counterfactual` gives each one's true value on the same decisions. The 20 seeds re-draw the exploration coins and the label delays. The world is not rerun, so what an explored approval changes later in that account is not counted |
| Volume (estimate) | About 1% of authorizations fall in the band, so the policy run gives at most about 900 explored approvals (1.85 million × 1% × 5%). Payments over $50 are never explored, so the real count is lower |

*Release checks.* All must hold on tuning customers before the scorer acts:

| # | Release check | Passes when |
|---|---|---|
| 1 | Beats both baselines | By more than the 95% interval, on the measures `cross-fraud-and-risk.md` gives ("When to build"). Against the rules alone: recall at the fixed false-decline rate, dollar-weighted recall and expected dollar loss. The rules are read at their own false-decline rate (notes on line 2); they give an action, not a probability, so PR-AUC and calibration error are not compared there. Against the rules plus the request-fields model, at the same false-decline rate: the same three, and PR-AUC and calibration error. Line 2 repeats the check on gate seeds, which are picked only after the candidate is frozen |
| 2 | Expected loss | Predicted fraud dollars among approved payments are within 20% of actual |
| 3 | Calibration | ECE of 0.02 or less, the proposal in `cross-ml-platform.md`. With fraud near 0.3% that is easy to meet. So in every score band that holds 400 or more fraud authorizations, predicted fraud ÷ actual fraud is also between 0.8 and 1.2 |
| 4 | Masked groups (ML-D3) | With any one group masked at serving, the scores of attack traffic do not fall, and recall stays at or above the request-fields model's |
| 5 | Segments (O4) | Card-present against online, high-risk merchant categories, cold-start stage, income type: no segment's false-decline rate is above 1.5 × the overall rate |
| 6 | Groups (CO-D5) | False declines by the synthetic group attribute (G7): highest ÷ lowest 1.25 or less, on 400 or more false declines per group. A planted-bias scorer is blocked. The attribute is never a feature (CO-C3) |
| 7 | Speed | The model step at or under 8 ms at p99 |
| 8 | Independent rerun | A model card, and a rerun of the evaluation by an agent that did not build the model (`cross-compliance.md`, model risk, tier 1) |

**7.3 P2P scorer**

| | |
|---|---|
| Purpose | Decide each P2P payment before money moves: send, hold with a warning and a one-time code, or block |
| Inputs | The sender's history; the payee's age and pattern of money in; links between sender and payee (shared devices, payees, IP addresses); amount and timing; a recent password, device or contact change (`cross-fraud-and-risk.md`, in-house models) |
| Method | Gradient-boosted trees on the same hot path, counters, flags and ladder as 7.2, with the same 50 ms budget |
| Label and maturity | Fraud if, within 60 simulated days of the payment, a dispute about it is decided as a takeover or a scam, or a review case confirms the payee as a ring or mule account. The 60 days are 15 for the report and 45 for the decision. Younger payments are censored (M3) |
| Training data (estimate) | About 360,000 P2P payments in the training run (20,000 customers × 180 days × 0.1 a day). About 1,500–2,500 carry a matured fraud label, most of them ring and mule flows. Scam payments alone: about 150–250 |
| Baseline it must beat | The FR-D2 rules: a warning and a 4-hour hold on the first payment over $100 to a new payee; 3 new payees a day |
| Metrics and targets | M1, with good payments held per 1,000 in place of false declines. Gate: line 8. Release: more scam and takeover dollars held than the rules hold at the same hold rate, by more than the interval. Good payments held are reported by group, not gated (CO-D5) |
| Evaluation design | As 7.2. Scam and mule traffic exists only if decision 5 adds those two attacks. Without them the scorer is judged on takeover drains and ring flows alone, and line 8 is dropped |
| Fails safely by | The rules, on timeout; one config change returns every decision to the rules. **Under 400 matured fraud labels in all:** the scorer is not released, the rules decide, and line 8 is read on the rules. **Under 400 for one kind** (likely for scams): that kind's release check is printed as a count, not a rate; line 8 is still read on the truth |

Whether a held scam payment is then cancelled depends on an assumption about the victim
(7.1). So line 8 counts dollars held or blocked, and the share cancelled is reported
beside it.

**7.4 Overdraft cover and the early-pay rule**

| | |
|---|---|
| Purpose | Set each customer's cover limit, and keep the entitlement that the hot path reads (U1, U7) |
| Inputs | Stage C's underwriting features, plus what the account adds: pay into our account, cover drawn and repaid, declines for lack of money. Never the group attribute (G7) |
| Method | Stage C's default model and limit policy, as they passed its gate (U3, U4, U8). The entitlement is recomputed nightly and after each deposit, with its reason codes (U15). Stage D retrains the model once on in-account outcomes (step 41) |
| Baseline it must beat | Stage C's model, unchanged. And a flat $25 limit for everyone eligible |
| Metrics and targets | Cover not repaid within 30 days ÷ cover drawn: 4% or less. Calibration by segment and cold-start stage (U11). Approval-rate ratio of 0.80 or more on the group attribute, with 400 or more customers per group (CO-C4). Reason-code parity and stability (CO-C5, CO-C6) |
| Evaluation design | Stage C's: held-out customers, matured outcomes only, the counterfactual truth for limits not offered (G6), the planted-bias candidate |
| Fails safely by | The retrained model goes live only if it beats Stage C's. It is not trained at all on fewer than 400 matured unpaid episodes, which is likely: Stage C's plan counts cover as rare. A missing or stale entitlement means no cover (section 5). The block flags work without the model (U7) |

The early-pay rule (section 5) is a rule, not a model, and tier 1 in `cross-compliance.md`.
Its baseline: credit the full amount to everyone with an announced deposit. Its targets are
in line 15, and its results are reported by group. It leans on the payroll checks (U5), the
cold-start stage (C1) and the cover model's score.

**7.5 Forecast on our own account data.** Stage B's shortfall forecast and alerts, fed by
the ledger instead of an aggregator. *Method:* Stage B's models, retrained; no new model
family. *Inputs:* Stage B's features, plus what only our account shows: holds, announced
pay, declines for lack of money, cover drawn. Cold-start stages count pay into our account
(C1), and pooled priors apply until stage 2 (C2). *Baseline:* the same models on
linked-account inputs, for the same customers. *Targets:* the memo's bar (line 12), and no
worse than the baseline; reported by cold-start stage and income type. *Evaluation:* Stage
B's passive scoring, read on the truth's path with no alert and no cover (G6), where a
shortfall is the first day the balance would go below $0; labels by maturity (M3). *Fails
safely:* Stage B's models on linked-account inputs stay live until the retrained ones pass.

**7.6 Review queue and simulated analysts** (O6). Stage C built the queue (its 7.9). Stage
D adds case kinds and volume.

| | |
|---|---|
| What enters | Scorer alerts; linked clusters of 3 or more accounts; disputes; identity reviews; a 5% audit sample of automatic declines, freezes and holds |
| Rank | Dollars at risk × uncertainty × the chance of acting in time. Uncertainty is Stage C's measure: how close the score is to the action cut-off. It is 1 at the cut-off and falls in a straight line to 0 at a probability of 0 or 1. It is 1 for any answer from rungs 2–4 and for an unclear identity check |
| Labels | As in Stage C, analysts never see the model score. Their outcomes are process labels with an arrival time, stored apart from the truth; they train the scorers as confirmed fraud, beside chargebacks |
| Checks and drills | At base settings the queue clears every simulated day, and outcomes match the truth at the analysts' accuracy less 2 points or better. The audit sample's estimate of false declines holds the true rate inside its interval (`cross-ml-platform.md`, truth checks). The ranking is compared with random order, in dollars saved per 100 reviews. Step 47 varies anchoring (0%, 10%, 30%) and analyst accuracy (70%, 90%, 95%, with the scorer retrained on each) |

**7.7 Monitoring and rollout** (O1–O5, O7, O8). The measures are defined in
`cross-ml-platform.md`. Stage D's part:

| Cadence (O1) | Watched |
|---|---|
| Minutes | p99 per step; share of answers from each rung; missing-value rate per feature group; approve, step-up and decline rates; failed reservations |
| Hours | Drift on scores, binned features, merchant category and amounts, weighted by SHAP importance (O2). Stand-in signals: failed step-ups, card freezes, disputes opened, returned payments, network fraud alerts (G5) |
| Weeks | Matured chargebacks; calibration; false declines by segment and by group; curves by origination week for card fraud, cover and early pay (O5) |

- Integrity alerts (timeout spikes, missing values, duplicate rates) are kept apart from
  behaviour drift (O3), which is read by segment (O4). Each alert has a one-page playbook:
  what happens by itself, and who is told (O8).
- Rollout (O7): shadow, then 1%, 10% and 100% of cards, by a hash of the card token. Each
  step needs p99 at or under 50 ms, a decline rate within 0.5 per 1,000 of what shadow
  predicted, and answers from rungs 2–4 at 1% or less. Rollback is one config change. The
  four steps are drilled in one fast-clock run of the tuning seeds (step 45).
- Drills, each in a run built to trip it: a shifted merchant mix is flagged within 24
  simulated hours; a feature-store outage raises an integrity alert, not a drift alert; a
  rollback returns decisions to the rules within 1 minute.

**7.8 LLM use.** As in Stages B and C, an LLM only rewords computed facts: the forecast, a
coaching line, a support reply about a date or an amount. Code fills every figure and checks
it (ML-B8). The LLM has no tools and cannot act on an account. Stage B's suite gains 50
Stage D cases; on any failure the template is sent.

**Model cards.** `ml/model_cards/` gets a card for the authorization scorer, the
request-fields model, the P2P scorer, the retrained cover model, the risk rules with the
early-pay rule, and the simulators (`simulator-v2.md`). Each has its dataset ids and the two
fixed sentences (decision 0001, rule 4; U17). The reference scorer gets none: it is a test
fixture.

## 8. Compliance and legal
Decision 0003 leaves these rules for a synthetic system. Shared detail is in
[cross-compliance.md](cross-compliance.md): CO-D1 to CO-D5 turn on here, and the earlier
parts stay on. Regulation for real customers is out of scope, because there are none
(section 3).

| Rule | What it means in Stage D | Who checks, and when | Blocked until done |
|---|---|---|---|
| Clear demo labelling (decision 0003; CO-A1) | The banner on every screen, statement, card image, message and exported report. A test walks every route | CI on every PR; you, before the hosted bank is switched on | Switching on the hosted bank (step 46) |
| Never imitate a real bank or brand (decision 0003; CO-A6, CO-D3, CO-D4) | Made-up names for the partner bank, the card network and the processor. Our own card art, with no network's marks. No screen claims a charter, deposit insurance or a partner bank; a test searches every template. Real company names in generated descriptions are an open decision (decision 14) | You, in review of steps 7, 9, 20 and 30; CI | Merging those steps |
| No real personal data (decision 0003; CO-A4, CO-B7, CO-C8) | Made-up identities, with id numbers in a format no real id uses. No document images. No free-text identity field. A made-up watchlist that never holds a real list entry or a real person's name | The data guard and CI on every commit; me, in review of step 10 | Merge |
| No card numbers (decision 0001, rule 1; CO-D2) | Cards are tokens. No column holds a number, an expiry date or a security code, test numbers included. Every card image and statement says "test". The guard blocks 13–19 digit runs | CI; you, in review of step 20 | Issuing any mock card |
| Vendor sandbox terms (decision 0003; CO-D1, CO-A8, CO-B5) | Only if decision 6 picks a sandbox. A row in `docs/compliance/vendors.md` and a one-page summary first, with CO-D1's question: is a sandbox offered to a system that will never go live? You accept the terms yourself. Sandbox hosts only | Me drafts, you accept, before the key is created | Creating the key; step 43 |
| Fair-lending and model-risk methods, practised on synthetic data (decision 0003; CO-C2 to CO-C7, CO-D5) | Cover refusals and lower limits carry reason codes. The disparate-impact check runs before every cover release, and false declines by group before every scorer release. Every decision has a record. The two scorers, the risk rules and the early-pay rule are tier 1: a full card, a rerun by an agent that did not build them, rollout by O7, your sign-off | You, at every release; the validating agent | That release |
| Ledger rules and owner review (decision 0001, rules 3 and 5) | Double-entry, append-only, corrections by reversal. `/services/cards/` joins `/services/ledger/` and `/services/payments/` in `.github/CODEOWNERS`, with Stage C's second reviewer (its decision 11) | You and the second reviewer, on every PR | Merge |
| Bank mechanics are practised, not certified | Account opening practises an identity check and a watchlist screen; disputes practise a process with time limits; all against mocks. Our steps and limits are settings (decisions 5 and 12), not a reading of any rule | You approve the settings in step 1 | Steps 17 and 28 |

These are methods, not legal findings. Nothing in this section is legal advice.

## 9. Security and fraud
No real money can be stolen. Stage D's fraud work is to inject attacks and measure the
controls. Threats FR-D1 to FR-D9, the hot-path controls and the loss labels are in
[cross-fraud-and-risk.md](cross-fraud-and-risk.md), Stage D, and are not repeated. The
rule values that file leaves to this plan are in the appendix (A1).

**A departure from the memo.** The memo buys fraud scoring first and builds its own models
at this stage (premise 5). Here nothing is bought at any stage: no real vendor is in the
loop (requirements, section 7), and a sandbox returns set answers, so it cannot score our
traffic. Rules stand where the bought score would: block lists, hard caps and burst
counters (steps 23 and 25). The rest of the memo's order holds: our own models follow in
shadow and then act (steps 37–45), "once there is volume and chargeback labels".

**Injected attacks.** They continue Stage C's F1–F7. "Episodes" are per held-out population
of 5,000 customers over 180 simulated days (assumptions; decision 5).

| # | Injected attack | Episodes | Threat there | Controls: rules first, then the model | Read on |
|---|---|---|---|---|---|
| F8 | Card testing (G3): 15–20 small online attempts on one card in about 2 seconds, then 1–5 larger purchases | 150 bursts | FR-D1 | Burst counters (R3); online use frozen after a burst; the scorer | Lines 2 and 4 |
| F9 | Stolen card details used with no test burst: 2–8 purchases over 1–3 days. A variant of F8 | 375 | FR-D1 | Hard caps; the scorer; step-up | Line 2. Left out of training in turn |
| F10 | Takeover soon after payday (G3): a new device or a password reset within 2 days of pay landing, then card spending, a P2P payment and a transfer out | 150 | FR-D4 | Step-up on a new device, a new payee, a large transfer or showing card details; a 24-hour hold on money out; cover blocked (U7); both scorers | Line 5 |
| F11 | Fake payroll (G3, G8): deposits dressed as pay, to unlock early pay and cover, then a cash-out | 150 accounts | FR-D5, FR-C5 | Payroll checks (U5); cold-start stage 2 before early pay; caps | Lines 7, 11 and 15 |
| F12 | Ring (G3): 5–20 accounts, as in Stage C's F4, that share devices, payees and IP addresses, open together, pass money around and cash out | 12 rings, about 150 accounts | FR-D3, FR-C3 | One account per device; the link job; clusters of 3 or more to the review queue; graph features | Line 6 |
| F13 | Mule: an account that takes P2P payments from many senders and moves the money on within a day. Not an agreed persona | 50 accounts | FR-D3 | The link job; the P2P scorer | Line 6 |
| F14 | Scam: an honest customer is talked into paying a new payee. Not an agreed persona | 150 payments | FR-D2 | A warning and a 4-hour hold on a first payment over $100; 3 new payees a day; the P2P scorer | Line 8 |
| F15 | False dispute: a customer disputes payments they made | 100 disputes | FR-D6 | Dispute count per customer; evidence shown to the analysts | Line 9 |
| F16 | Funding fraud: money pulled in from a linked account is later returned as not agreed to | 50 | FR-D9 | Pulled-in money cannot leave for 3 days; a pull limit on new accounts | Reported, not gated (150 pooled). Target: 90% or more of returned dollars still held when the return arrives |
| F17 | Early-pay pullback: pay is announced and credited, then never arrives or is reversed | 150 | FR-D5 | The early-pay rule and its caps | Line 15 |

- **Counts and rarity.** Pooled over the three populations, each gated attack has 450 or
  more episodes, and each card attack (F8–F10) 1,800 or more fraud authorizations (ML-S18).
  Fraud authorizations come to about 5,550 per population: 3,075 + 1,875 + 600 for F8, F9
  and the card part of F10, or 0.3% of 1.85 million (G4). About 8% of accounts are
  attacker-held (F11, F12, F13, F16), against Stage C's 3% of users who opt in. That share
  is set to reach the counts; the range runs move it with the fraud rate (0.1–0.5%).
- **F13 and F14 need your yes** (decision 5; `cross-fraud-and-risk.md`, decision 9). Without
  them FR-D2 and part of FR-D3 have rules but no injected test, and line 8 is dropped.
- **Attacks just under each rule** (`cross-fraud-and-risk.md`, persona rule 7; its
  decision 11). If you say yes there, step 4 adds its ten Stage D variants to the open
  runs, and the sealed pack takes one per rule beside its four. Reported for each: the
  dollars one episode takes, against the hard caps. Each line is read without the variants
  and printed with them (proposal).
- **What nothing stops.** F9's first purchase, F14 when the victim confirms after the
  warning, and F17 from an honest employer cannot be seen in advance. Caps bound them.

**Automatic stops.** Each must trip in a run built to trip it:

- A reconciliation difference: the two stops in section 5 (FR-D7).
- The partner's daily file is over 24 hours late: transfers out and new cover stop. Card
  payments go on under the hard caps.
- Fraud dollars let through in a simulated day pass 3 times the 7-day average: decisions
  return to the rules, and you are told.
- The mock KYC service is down: no new accounts (the FR-C8 pattern).
- Kill switches, each one config change: account opening, transfers out, P2P, new cover,
  early pay, scorers to rules only.

**Threats to the synthetic system itself.**

| Threat | Control |
|---|---|
| A secret leaks: a mock's signing key, the hot store's password, the database URL or a sandbox key | Each is an environment variable, set once on the host and marked `preserve()` in `.railway/railway.ts`. None is ever in git, a log or CI. Local runs make throwaway keys. A guard pattern per key format; start-up refuses a missing or default value; no agent holds a vendor key (FR-A1, FR-A8, FR-B5) |
| A production host or key is used by mistake | A list of mock and sandbox hosts in code; start-up refuses anything else (CO-B5) |
| A forged or replayed message from a mock or a sandbox moves money | Every partner and processor message is signed with those keys; signature and timestamp are checked; intake is keyed by event id (the FR-B4 pattern) |
| Real details reach the system: someone takes the screens for a real bank, or a fixture or a sandbox test carries real data | The banner; the no-bank-claims test (CO-D3); no free-text identity or card field (CO-B7); made-up identities, and a sandbox gets only its documented test identities (CO-C8); the data guard, and a log scan for card-number-like values (CO-D2) |
| The truth leaks into a model, or the sealed pack into training | Truth in its own schema; the import test, which also keeps the reference scorer out of the scorer package; the candidate's tag must be older than the sealed merge (ML-S14) |
| A bug, a staff action or an edit moves money or raises a limit without bound | The database refuses updates and deletes, and a test tries both. Hard caps in code; idempotency keys; staff cannot post entries; every staff action is recorded; a cap change needs your review (FR-C7) |
| Text in a payment or a support case steers the LLM; the simulators' controls are reached from outside | Computed facts only, no tools, the figure check (FR-B6). Admin routes need a service key and are off the public network (FR-B14) |

**Who reviews.** An agent that wrote none of Stage D's code reruns the injected tests.
Then me runs a security review against this section, as part of the launch check (step
46). You read it before approving the tag (`cross-fraud-and-risk.md`, "Who reviews, and
when").

## 10. Build steps
Owners: **me** is the assistant leading the build, **agent** is a coding sub-agent, **you**
is the founder. Sizes are estimates: S under half a day, M up to 2 days, L longer.

| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | `stage-d/assumptions`: a decision record in `docs/decisions/` with the simulator assumptions (7.1), the gate numbers, the homes of new code, mock or sandbox, the ledger posting table, the column lists and the appendix's tables (decisions 2–7 and 14; later decisions are added as they are made) | me drafts, you decide | S | — |
| 2 | `stage-d/guards`: a card-token format the data guard passes; guard patterns for the mocks' signing keys and the hot store's password; the no-bank-claims and banner tests; start-up refusal of missing or default secrets and of hosts that are not mocks or sandboxes; `/services/cards/` in CODEOWNERS | agent | S | gate in |
| 3 | `stage-d/sim-card-network`: the card-network simulator (ML-S11): the authorization stream (G1), duplicate retries (G2), timeouts, network fraud alerts, the stand-in rule, a recorded-file mode | agent | L | gate in |
| 4 | `stage-d/sim-attacks`: attacks F8–F17 with truth labels; the fraud-rate setting (G4); the controls-off check; the variants just under each rule, if agreed (section 9) | an agent that writes no scorer code | L | 3 |
| 5 | `stage-d/sim-labels`: card labels with arrival times (G5): chargebacks, disputes, returns, freezes, network alerts; counterfactual outcomes for authorizations and step-ups (G6) | agent | M | 3 |
| 6 | `stage-d/sim-customers-analysts`: honest customers' use of the account (7.1); simulated analysts (ML-S9) for authorization alerts, disputes and identity reviews | agent | M | gate in |
| 7 | `stage-d/mock-partner-bank`: Stage C's mock rail grown into the mock partner bank: bank layer, platform layer, signed events, daily files, announced deposits, transport failures | an agent that writes none of steps 12–14 | L | gate in |
| 8 | `stage-d/break-injector`: the 10 kinds of break with their correction delay; truth in `labels_breaks`; an off switch for paired runs; a totals-only reconciliation for the freeze check | the same agent as step 7 | M | 7 |
| 9 | `stage-d/mock-processor`: the mock card processor: tokens, signed requests with a deadline, stand-in answers, settlement files, refunds, chargeback messages, its own records | agent | L | 3 |
| 10 | `stage-d/mock-kyc`: Stage C's simulated identity provider plus a made-up watchlist with planted matches and an outage switch | agent | M | gate in |
| 11 | `stage-d/sim-harness`: `simulate` grown to the bank: one simulated day through world, mocks, services, ledger and reconciliation; fast and real clocks; paired runs; dataset ids (ML-S13); events per second measured. Later service steps plug into it | me | L | 3–10 |
| 12 | `stage-d/ledger-deposits`: the nine accounts of section 5 and their postings; `holds`; the backing rule; the hot-store agreement check | agent | L | gate in |
| 13 | `stage-d/partner-interface`: `PartnerBankClient`, grown from `RailClient`, with the mock as its one full implementation; signature checks; intake keyed by event id | agent | M | 7, 12 |
| 14 | `stage-d/recon`: the daily reconciliation: 8 checks; break records and cause rules; found, explained and closed; stops; the break queue; the run report | an agent that wrote neither step 7 nor step 8 | L | 8, 12, 13 |
| 15 | `stage-d/balance-export`: the nightly balance export and the rebuild drill | agent | S | 12 |
| 16 | `stage-d/audit-bank`: authorization decision records, staff actions and switch changes; the rebuild check sampled by rate (CO-C7) | agent | M | gate in |
| 17 | `stage-d/onboarding-account`: application, identity check through `IdentityClient`, watchlist screen, review path, account opening at the partner | agent | M | 10, 13, 16 |
| 18 | `stage-d/payments-transfers`: deposits with payment type and originator (G8), pulls with the 3-day hold, transfers out, returns | agent | M | 13 |
| 19 | `stage-d/p2p`: payees, P2P payments, limits, the new-payee warning and hold | agent | M | 12, 16 |
| 20 | `stage-d/cards-issuing`: `services/cards` with `ProcessorClient`, card tokens and states, freeze; no column for a number, an expiry date or a security code | agent | M | 9, 17 |
| 21 | `stage-d/auth-hot-path`: the authorization endpoint with stubs for rules, model and policy: signature check, deadline, parallel lookups; time per step (ML-D2); breakers; the local cache; the no-retry test (R1, R2, R6) | agent | L | 16, 20; decision 8 |
| 22 | `stage-d/auth-money`: the atomic reservation and the decision log; hold posting exactly once per trace id; settlement, refunds and hold expiry; the crash drill | agent | L | 12, 21 |
| 23 | `stage-d/burst-counters`: atomic, de-duplicated counters over 10 seconds, 1 minute and 5 minutes (R3); the three replay tests | agent | M | 21 |
| 24 | `stage-d/load-replay`: the load replayer (ML-S12); a recorded file of 6 million authorizations; a run at 1,000 per second and a short one at 10,000 per second on one worker, to size the test | agent | M | 3, 22 |
| 25 | `stage-d/risk-rules`: the values in the appendix (A1); block lists; hard caps; the rules rung (R4); one-time codes; automatic stops; kill switches | agent | M | 19, 22, 23 |
| 26 | `stage-d/early-pay`: announced deposits, the early-pay rule and its caps, take-back, write-off | agent | M | 18; decision 11 |
| 27 | `stage-d/cover-in-account`: opt-in; Stage C's entitlement and block flags mirrored into the hot store (U7); the draw; repayment; write-off; pricing code that cannot import underwriting | agent | M | 22; decision 10 |
| 28 | `stage-d/disputes`: intake for the 6 kinds; freeze or block; provisional credit; timers; outcomes; reversals; chargeback messages to and from the mock processor | agent | L | 5, 18, 19, 22; decision 12 |
| 29 | `stage-d/review-queue`: Stage C's queue with the new case kinds and its ranking (O6); the 5% audit sample; the staff console; support cases | agent | M | 6, 14, 17, 25, 28 |
| 30 | `stage-d/app-account`: screens for opening an account, the card, adding money, activity, declines and step-ups | agent | M | 17, 18, 20, 22 |
| 31 | `stage-d/app-cover-disputes-help`: screens for early pay, cover, P2P, reporting a problem, help and closing the account | agent | M | 19, 26, 27, 28, 30 |
| 32 | `stage-d/pipeline-events`: the event stream; long-window counters; the hourly link job; feature tables with point-in-time joins; the served-vector log (M4); the online-against-batch test (ML-D1) | agent | L | 12, 16, 23; decision 17 |
| 33 | `stage-d/reference-scorer`: a scorer trained on the truth's labels with no delay, kept in the evaluation package, and a rules-only run. They show that line 2 can be passed and that rules alone miss it | an agent that builds none of steps 36–40 | M | 4, 5, 11, 25, 32 |
| 34 | `stage-d/sim-freeze`: the acceptance checks in 7.1; the simulator card; tag `sim-v2` | me runs; an agent that wrote no simulator reruns the checks; you approve | S | 11, 14, 25–28, 32, 33 |
| 35 | `stage-d/sealed-pack`: 4 attack variants and 2 kinds of break, plus one variant per rule if agreed, on their own branch until step 50 | an agent that writes no scorer, ledger or reconciliation code | M | 34 |
| 36 | `stage-d/scorer-data`: the training and tuning runs with rules acting and vectors logged; maturity joins and censoring (M3); the no-resampling test (M2); the rebuild test (M4) | me | M | 32, 34 |
| 37 | `stage-d/auth-scorer-v1`: `ml/src/shortfall_ml/fraud/`: features, the model with flags and masked groups (R5), the request-fields model, calibration, baselines, the leave-one-attack-out retrains, release checks, cards | me | L | 36 |
| 38 | `stage-d/policy-and-ladder`: the expected-loss policy and cut-offs (R2); the four rungs wired into the hot path (R4); fallback drills | me | M | 37 |
| 39 | `stage-d/exploration-ope`: capped exploration at 5% with logged probabilities; the policy run; the three estimators on ML-C8's harness; the no-support rule; the truth check over 20 seeds (R7) | me | M | 38 |
| 40 | `stage-d/p2p-scorer-v1`: labels with the 60-day window, features, model, hold policy, the under-400 fallback, release checks, card | agent | M | 36, 38 |
| 41 | `stage-d/cover-retrain`: the cover model retrained on in-account outcomes, if 400 unpaid episodes exist; fairness check; reason codes; card | me | M | 27, 36 |
| 42 | `stage-d/forecast-account-data`: Stage B's models on ledger inputs; the report against linked-account inputs | agent | M | 12, 26, 36 |
| 43 | `stage-d/sandbox-adapter`: one sandbox behind one of the three interfaces, with contract tests. Only if decision 6 says yes | agent | M | 13; decision 6 |
| 44 | `stage-d/trial-deploy`: in week 8, the hot store and the new services on the host, with their secrets set by `preserve()`; the host's limits and price read off; the soak's design confirmed | me runs, you set the secrets | S | 2, 22, 30 |
| 45 | `stage-d/rollout-monitoring`: the rollout switch and its three gates (O7), with the drill run; monitors for the three cadences (O1–O5); playbooks (O8); drills | agent | M | 38 |
| 46 | `stage-d/launch-check`: `ml/src/shortfall_ml/eval/stage_d.py`; the launch-check run; the injected tests rerun by an agent that wrote none of the code; the security review; the launch report; tag `stage-d-rc1`; the hosted bank switched on | me; you approve the tag | M | 15, 29, 31, 39–42, 44, 45 |
| 47 | `stage-d/range-runs`: the 24 world runs and 4 retrains of 7.1 on the frozen candidate; the anchoring replay; the range report | an agent that built no scorer | M | 46 |
| 48 | `stage-d/load-test`: the frozen candidate at 1,000 and 10,000 per second for 10 minutes each, then with one dependency slowed (R8, R6) | me | S | 24, 46 |
| 49 | `stage-d/soak`: 14 real days: the live cohort, a probe every minute, daily reconciliation, planned outage drills; the uptime report | me runs, you watch | M | 46; decision 13 |
| 50 | `stage-d/exit-review`: you pick the gate seeds; the sealed pack is merged; six evaluation runs; the two-column report; the kill/continue record in `docs/decisions/`; the repository-split review | me drafts, you decide | M | 35, 47, 48, 49 |

Each step is one branch and one PR.

Step 1 is gate work and can start tomorrow: it is a document. Steps 2–50 start on day 0.
The simulators and mocks are built first (3–11), and every later step runs on them.

Calendar (estimate, four agents at once):

| Weeks | Steps | Must be true at the end |
|---|---|---|
| 1–3 | 2–10, 12, 16 | The simulators and mocks emit a simulated day. The new ledger postings pass their invariants |
| 3–5 | 11, 13–15, 17–24 | A card payment travels from the network simulator to a ledger hold and reconciles. The hot path is measured at 1,000 per second |
| 5–7 | 25–35 | Every flow works. `sim-v2` is frozen at the end of week 7: the last day a gate number may change |
| 7–10 | 36–42, 44, 45 | The scorers have been through their release checks and the rollout drill. The trial deploy ran in week 8 |
| 11 | 46 | The launch check passes; `stage-d-rc1` is tagged; the hosted bank is on |
| 11–13 | 43, 47–49 | The soak, the load test and the range runs are done |
| 13–14 | 50 | The evaluation runs, the report, the review |

In all: 6 S, 32 M and 12 L steps, about 71–127 agent-days (estimate). The longest chain is
steps 3, 9, 20, 21, 22, 28, 34, 36, 37, 38, 39, 46: about 24–41 working days, then the
14-day soak. If late, cut in this order: step 43; step 41 (Stage C's cover model stays
live); step 42 (Stage B's models stay on linked-account inputs, and line 12 is read on
them); then one end of each range in step 47. Nothing else on the gate table is cut.

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Real money, losses, legal work, licences, a partner bank | $0 | $0 | Decision 0003. The memo's 6–12 months and $250K–$1M+ are for a real partnership, which is out of scope (section 3) |
| Sandboxes: banking-as-a-service, card processor, identity | not known | not known | Only if decision 6 picks one. Terms and prices not checked |
| Hosting: the hosted synthetic bank, the hot store, the 14-day soak | — | not known | Stage B's host; its price list, and the trial deploy in week 8 (step 44) |
| Machines for the load test at 10,000 per second | not known | — | Step 24 sizes it. Decision 8 sets a spending ceiling first |
| Compute for simulation runs; software | $0 new | — | Estimate: one machine for about 65 hours, for about 117 million events (run budget, 7.1). Step 11 measures the real rate. LightGBM, SHAP and the hot store's software are open source |
| LLM calls | — | not known | No new use. 50 more suite cases per prompt version, at Stage B's provider and price |
| Build effort | 71–127 agent-days | — | Estimate: 6 S at half a day, 32 M at 1–2 days, 12 L at 3–5 days. What an agent-day costs is not measured |
| Your time | about 16 hours | — | Estimate: the decisions; reviews of ledger, payments and cards PRs; two freezes; the launch check; the review |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| The models learn the simulators, not the world | Every number may flatter the system | Nothing in this project: real data is ruled out. Bounded by held-out seeds, an attack left out of training, the sealed pack and the range runs | Every report; the review |
| The same team writes the simulators, the mocks and the system under test | The test could be passed by construction; reconciliation finds only the breaks we imagined | The freeze before scorer code; the can-fail checks; separate agents and the import tests; the sealed pack, with 2 kinds of break; gate seeds picked after the tag; a sandbox adapter if decision 6 says yes | Steps 7, 34, 35, 46 |
| The 21 assumptions in 7.1 have no data behind them | Every rate moves with them | Your approval of each base value (decision 5); the 24 range runs and 4 retrains | Step 1; step 47 |
| Can the hot path hold 50 ms at p99 at 10,000 per second? Where does that test run, and at what cost? | Line 3 fails, or cannot be run | Step 24's sizing run on one worker; decision 8 | Week 5 |
| Reserving money inside the 50 ms may not fit the budget | The reserve-and-record step (10 ms in 7.2) eats the slack | Step 22's timings. If it does not fit: decision 8 reopens, with the reservation moved behind the answer for small payments | Week 5 |
| The hot store: its counters may be inexact under load, and its balances can drift from the ledger, because holds post after the answer | Double counts or missed bursts; a wrong available balance | Step 23's three replay tests; reconciliation check 8; the crash drill in launch criterion 12 | Week 5; step 46 |
| The fast clock hides real-time faults: cut-off times, clock skew, slow files | Faults show up only when live | Windows keyed on event time; the trial deploy; the 14-day soak on the real clock | Steps 44, 49 |
| Too few labels: explored approvals (about 900 at most), scam payments (150–250), unpaid cover episodes | Intervals too wide to rank policies; a scorer or a retrain that cannot be released | The counts from the training run and the policy run. Then the under-400 rules in 7.3 and 7.4, or a larger exploration share inside the same caps | Steps 36, 39 |
| Run time: about 65 machine-hours, at an event rate nobody has measured | Slow iteration; a late review | Step 11 measures it. If over budget: fewer range runs first, then fewer customers per population, never under 400 episodes per gated attack | Week 5 |
| The early-pay caps and line 15 rest on one seed's pay data | A line that cannot be passed, or a cap that never binds | Acceptance check 3 measures both again; decision 11 | Step 34 |
| Neighbours differed in wording until the consistency pass of 2026-12-09. Now the index and the cross files head Stage D "mock-first"; Stage C's Out table says cover for pulled bills is not planned and that sandbox integrations are optional here; `cross-fraud-and-risk.md` points to the appendix (A1) for the rule values. What is left: a later revision of one plan leaves a stale quote in another | A reader finds two answers | Decisions 6 and 10. Each revision greps the other plans for what it quotes | Before this plan is agreed |
| A sandbox: will a vendor give one to a system that will never go live, and on what terms? Do its announcements, files and step-ups match our mocks? | No sandbox adapter; the mocks' shapes stay assumptions | Ask at sign-up (CO-D1, CO-A8); the sandbox's documents | Before step 43 |
| 50 pull requests and one owner | Reviews stall, or errors pass unseen | Stage C's decision 11; me reviews each PR first; the week-7 checkpoint | Day 0; week 7 |

## 13. Decisions needed from you
In the order the answers are needed. The numbers are the first draft's, because other plans
cite them; 17 is new.

**Now.**

- [ ] **1.** Agree this plan's scope, and let step 1 start. It is a document.

**Before step 1 ends, in week 1.** Steps 2–12 build from these.

- [ ] **2.** Gate in: overdraft cover's CONTINUE at Stage C's review, with a default model
  setting its limits, plus the readiness rows in section 2.
- [ ] **3.** The gate numbers and test rules in section 2: the 14 launch criteria; the 15
  lines; 20,000 training, 5,000 tuning and 3 × 5,000 held-out customers, each held-out
  population run with and without breaks; 400 events behind every rate; the sealed pack; one
  4-week retry; the defect rule; a run budget of about 65 machine-hours. **Line 2, decided
  2026-12-09:** PR-AUC is compared with the request-fields model only; the rules alone give
  no probability and are read on recall and dollars. The rest of this decision is open.
- [ ] **4.** The review date: day 0 plus 14 weeks, written into section 2 on day 0. And four
  agents working at once.
- [ ] **5.** The simulator assumptions for `sim-v2` (7.1 and section 9), and that you
  approve the freeze. Two attacks are beyond the four agreed personas: scam payments (F14)
  and mule accounts (F13). `cross-fraud-and-risk.md` asks the same in its decision 9, and
  asks for a variant just under each rule in its decision 11.
- [ ] **6.** Mock only (recommended), or also one sandbox adapter: a banking-as-a-service
  provider's, a card processor's or an identity-verification vendor's. No vendor is named
  until its sandbox terms have been read (CO-D1).
- [ ] **7.** Homes of new code: the mocks in `services/simulator/`, as in Stages B and C;
  reconciliation in `services/ledger`; disputes in `services/payments`; the hot path in
  `services/cards`; the staff console in `services/api`. And `/services/cards/` added to the
  owner and second-reviewer paths.
- [ ] **14.** Names: made-up names for the partner bank, the card network and the processor.
  And whether account screens may show the generator's real company names
  (`cross-compliance.md`, decision 1; Stage B, decision 16).

**Before the step named.**

- [ ] **8.** Step 21, week 3. The hot path: the 50 ms covers the whole answer, with the
  money reserved and the decision recorded; holds post to the ledger within 1 second; the
  hot store (Redis or Valkey, or another); the language of the hot path; where the 10,000
  per second test runs, and a spending ceiling for it.
- [ ] **10.** Step 27, week 5. Overdraft cover in the account, on Stage C's rules: card
  payments only, not pulled bills; $25–100 from $25; $1.50 for each $25 or part; no fee for
  a decline; unpaid at 30 days, written off on day 60.
- [ ] **11.** Step 26, week 5. Early pay: who is eligible; the first $1,000 of a deposit, in
  full or in half by the cover model's score; a cap on the total out at once of $300 times
  the customers in the run ($1,500,000 per 5,000); take-back after 2 days.
- [ ] **12.** Step 28, week 5. Disputes: the six kinds; recorded the same day, credited by
  day 10, decided by day 45; a provisional credit, yes or no; review after 3 disputes in 90
  days.
- [ ] **17.** Step 32, week 5. The link job runs hourly, not daily as
  `cross-fraud-and-risk.md` starts it. Reason: a ring opens and cashes out inside a day,
  and a mule moves money on within a day (F12, F13), so a daily job flags both after the
  money has left. Cost: 24 runs a day over that day's new devices, payees and IP addresses.
- [ ] **9.** Step 38, week 8. Operating points: cut-offs fitted to 2 false declines and 10
  step-ups per 1,000 good authorizations; the rules-rung table; exploration at 5% with its
  caps, a clip of 20, and the doubly robust estimate as the gated one; false declines
  across groups at 1.25 or less (CO-D5; `cross-compliance.md`, decision 16).
- [ ] **13.** Step 49, week 11. The soak: 14 real days, 500 customers, 99.9% of probes, on
  Stage B's host.

**At the review.**

- [ ] **15.** The repository split: the triggers in section 5.
- [ ] **16.** Keep the hosted synthetic bank running or switch it off, and whether the demo
  shows the account.

## Appendix: reference tables
Two sets of settings kept outside the template's 13 sections, so the plan reads in one
pass. Step 1 copies them into its decision record, where each row is reviewed.

**A1. Rule values** (section 9). Starting values for the items `cross-fraud-and-risk.md`
leaves to this plan. All are proposals, tuned on tuning seeds only.

| Rule | Starting value | Answers |
|---|---|---|
| Burst on one card | 5 authorizations inside 10 seconds: the 5th and later get a step-up or a decline. Online use is frozen until the customer confirms | F8 |
| Card payments per card per hour | 20 | Scripted use |
| Card spend per day | $1,000 | Bounds a stolen card |
| First P2P payment to a new payee | Over $100: a warning and a 4-hour hold | F14 |
| New payees per day | 3 | F14, F10 |
| P2P and transfers out per day | $500 in an account's first 30 days; $2,000 after | F10, F12 |
| One-time code | A new device; a new payee; a transfer over $250; showing card details | F10 |
| After a change of password, email, phone or device | For 24 hours: no P2P, no transfer out, no new cover; card payments are stepped up | F10 (U7) |
| Money pulled in from a linked account | Cannot leave for 3 days. $250 a day at most in an account's first 30 days | F16 |
| Accounts per identity, and per device | 1 (Stage C's rules) | F12 |
| Disputes per customer | 3 in 90 days sends the next one to review | F15 |
| Linked accounts | A cluster of 3 or more goes to the review queue. Money out of the cluster stops when 3 of its accounts are labelled fraud | F12, F13 |

The rules rung of the fallback ladder (7.2, rung 3; R4):

| Rules rung (proposal) | $25 or less | $25.01 to $100 | Over $100 |
|---|---|---|---|
| Card-present | Approve | Approve | Step-up |
| Online, ordinary merchant category | Approve | Step-up | Step-up |
| Online, high-risk merchant category | Step-up | Step-up | Decline |

**A2. Injected breaks: the 10 known kinds** (section 5). Check numbers are those of the
daily reconciliation.

| Kind | What the injector does | Caught by check |
|---|---|---|
| `dropped_event` | An event in the partner's file never reaches us | 5 |
| `duplicate_event` | One movement arrives twice under two ids | 4, 5 |
| `out_of_order` | A settlement arrives before its authorization, or a return before its transfer | 5; it closes when the missing event arrives |
| `amount_changed` | The amount in the file differs from the event by 1 cent to $50 | 4, 5 |
| `settle_not_hold` | A settlement for an authorization we never approved | 5 |
| `late_file` | The daily file arrives up to 36 hours late | The run's status |
| `unknown_bank_item` | A credit or debit in the pooled account that belongs to no customer | 2; posted to `suspense` |
| `offsetting_pair` | Two errors on different customers that cancel in the total | 4, 5 |
| `layers_disagree` | The platform layer's balances no longer sum to the bank layer's pool | 6 |
| `day_boundary` | An event dated one side of midnight by us and the other by the partner | 5, with a one-day window |
