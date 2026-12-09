# Plan: Stage C — micro-advances

Date: 2026-12-08 · Status: draft

Stage C builds two small credit products for synthetic users. Overdraft cover pays the gap
when a card payment would take the linked account below $0. An earned-wage advance is asked
for by the user against wages already earned. It worked if, on synthetic users and scenarios
the models never saw, each product at least breaks even per disbursement at stated fees, 95%
or more of disbursements are repaid within 30 days, limits are fair across the synthetic
group attribute, and the ledger reconciles to the cent.

All users and all money are synthetic, for good
([decision 0003](../decisions/0003-synthetic-users-only.md)). Every threshold and assumption
below is a proposal for you to confirm (section 13). Results describe the system inside its
own simulated world and nothing more (section 3, limitations).

Ids: bare ids such as U5, G6 and M3 are requirements in
[requirements-risk-ml.md](requirements-risk-ml.md). `ML-`, `FR-` and `CO-` ids are parts of
[cross-ml-platform.md](cross-ml-platform.md), [cross-fraud-and-risk.md](cross-fraud-and-risk.md)
and [cross-compliance.md](cross-compliance.md).

## 1. Goal
Show, inside the simulation, that two credit products with separate, explainable default
models (U1) get repaid and pay for themselves, on users and scenarios the models never saw.

Single metric: **contribution per disbursement of $0.00 or more, for each product**, on
held-out synthetic users, in the base scenario and in at least 3 of the 4 sealed scenarios
(section 2, row 3).

- A disbursement is one earned-wage advance, or one cover episode: every card payment
  covered from the first one until that cover is repaid.
- Contribution = fee collected − principal not repaid within 30 days − variable cost.
- Fee and cost are stated assumptions, not measurements (decision 2). Fee: $1.50 for each
  $25 drawn or part of it, collected with the repayment, the same for everyone. It is
  charged on the amount drawn, never on the limit. Variable cost: $1.00 per disbursement.

| Amount drawn | Fee | Left after cost, if repaid | Break-even default rate |
|---|---|---|---|
| $25 | $1.50 | $0.50 | 1.9% |
| $50 | $3.00 | $2.00 | 3.8% |
| $100 | $6.00 | $5.00 | 4.7% |
| $200 | $12.00 | $11.00 | 5.2% |

Break-even default rate = (fee − cost) ÷ (amount + fee).

**Why the fee grows with the amount.** The memo asks for a flat fee or tip, shown upfront,
never compounding, with the model setting the limit and not the price. All of that stays.
But U2 picks each limit by expected margin minus expected loss. Under one flat fee, a larger
limit adds loss and no margin, so the rule would always pick the smallest limit. A flat fee
per $25 step fixes that, and still never depends on the user.

## 2. Gate in / gate out
- **Gate in** (all must be true):
  1. Stage B passed its synthetic exit test
     ([stage-b-forecast-app.md](stage-b-forecast-app.md), section 2).
  2. Stage B's pipeline holds 1,000+ counted synthetic user-months of transactions, daily
     features and forecasts ([README.md](README.md); Stage B's row 11).
  3. Two rows of that test are named here, because Stage C leans on them (decision 12).
     - Row 5: "P10–P90 holds the real balance 80% to 86% of the time (standard users); 75%
       or more on the hard sets pooled and before cold-start stage 2; 60% or more in every
       hard cell." The soft rule in 7.3 reads the P10 balance.
     - Row 11: the feed runs one day at a time and reacts to what the app does, so that
       money we send can change what happens next.

  Where row 5 stands on 2026-12-08, for the Stage A simulation with fix 1
  ([stage-a-concierge-forecasts.md](stage-a-concierge-forecasts.md), 7.2 and 7.3): the
  range holds 0.82 on standard data, 0.73 on hard data over 8 development seeds and 0.35 on
  cold-start accounts. Only the first passes.
  [ml-forecast-followup.md](ml-forecast-followup.md) reads 0.74 on hard data, on seed 1207
  alone.

- **Kill / continue:** one review, **12 weeks after gate in** (estimate; section 10 shows the
  fit). Earliest date: **2027-06-08**, if Stage B passes at its first review on 2027-03-16.
  A retry, if needed, is judged no earlier than **2027-07-06**. The real dates are written
  here the day the gate opens (decision 15).

**How the test is run.** Fixed now, so the result cannot be bent later:

1. **Frozen simulator.** The simulators (7.1) are tagged `sim-v1` before any trained model
   or limit-policy code is written. Until then the numbers in this section may change, in
   writing. After it, a change needs a new version, your sign-off and a rerun of its checks.
2. **A test that can fail.** At the freeze, four reference policies (7.1) run on open
   seeds, where the open scenarios stand in for the sealed ones. Each must land where this
   table says, or the simulator is not frozen.

   | Reference policy | Must land |
   |---|---|
   | Naive: the top limit for everyone who opts in, no checks | KILL, both products |
   | The rules of 7.3 | Short of CONTINUE on at least one of rows 1–3, on the point estimate, each product |
   | $50 for everyone who passes the knockouts | The same |
   | Oracle: reads the simulator's true settings for a user, never a future random draw (Stage B's definition) | CONTINUE on rows 1–3 and 7, both products |

   If the naive policy survives or the oracle fails, the simulator is too easy or too hard.
   If the rules or the flat $50 meet all three rows on the point estimate, the lines are too
   low: they are raised, in writing, before the freeze. An oracle with foresight is printed
   as a ceiling and is never a check.
3. **Held-out users.** Three populations of 5,000 synthetic users × 270 simulated days
   (start size), on gate seeds you pick after the candidate is tagged (ML-S15). Every gated
   rate rests on 400 or more events: the harness adds users until it does (ML-S18). Under
   100 events, a rate is printed with its interval and cannot pass or fail a row.
4. **Sealed pack.** Four scenarios and one attack variant, written by an agent that writes
   no model code, kept on their own branch and opened once, at the review.
5. **Frozen candidate.** Checks, rules, models, limit policy and reason tables are tagged
   `stage-c-rc1` before the gate seeds are picked and the sealed branch is merged. Nothing
   is retrained during the evaluation.
6. **Matured outcomes only (M3).** A disbursement counts once it is 42 days old: 30 days,
   plus up to 12 calendar days for a pull made on day 30 to settle (3 business days) and
   come back (5 more). Younger ones are left out, never counted as repaid.
7. **Counts and ids.** Every rate carries its count, a 95% interval resampled by user, the
   dataset id and the simulator version (ML-S13). Rows 1–4 use what the system could see;
   the truth is printed beside them. Rows 5–7 need the truth tables.
8. **Reading a row.** Rows 1–7 pool the three populations. In rows 1–3, a base-scenario
   CONTINUE line must hold at the worse end of the 95% interval. Every other line, KILL
   lines included, is read on the point estimate. Row 4 states its own reading. A product
   with any one population past a KILL line is in between at best.

**Rules for the sealed pack** (public; you check the pack against them):

- The author may move any assumption (7.1; step 1's record) to anywhere inside twice its
  training range, and add one income type, one scenario and one attack variant that uses
  only the signals in section 9.
- The author may not change the fee list, the cost, the ledger rules, the label definitions
  or the rules of this test.
- Four scenarios, one of each kind: a wave of income shocks; a month of high seasonal
  spending; an income type absent from training, with short histories; a second behaviour
  model, written from 7.1's summary and not from its code.
- A scenario is sealed only if the oracle, rebuilt on that scenario's own tuning seeds,
  reaches CONTINUE on it. A scenario no policy could pass tests nothing.
- Nobody who writes model code reads the branch before the review (decision 13).

| # | Measure (held-out users, frozen candidate) | Judged | CONTINUE (all must hold) | KILL (any one) |
|---|---|---|---|---|
| 1 | Repayment: disbursements repaid in full within 30 days | Each product | 95% or more in base; 90% or more in every sealed scenario | Under 90% in base |
| 2 | Loss rate: principal not repaid within 30 days ÷ principal disbursed | Each product | 4% or less in base; 8% or less in every sealed scenario and in each doubled-risk run (walkers, job losses and attackers at twice base, one at a time) | Over 8% in base |
| 3 | Unit economics: contribution per disbursement at the stated fee and cost. Reach: share of applicant-days with a limit by the policy's own choice, among honest users at cold-start stage 2 with a true pay source | Each product | Contribution of $0.00 or more in base and in at least 3 of 4 sealed scenarios. Reach of 50% or more in base | Contribution under −$1.00 in base |
| 4 | Calibration (M1, U11): actual ÷ expected defaults | Each product | Overall, for defaults and for dollars lost: 0.80 to 1.25. In each risk decile, income type and cold-start stage with 400 or more matured disbursements: the ratio's 95% interval overlaps 0.80–1.25. ECE is printed, not gated | None: a miss is "in between" |
| 5 | Approval fairness (7.7): share of applicants who hold a limit by the policy's own choice, lowest ÷ highest group of the synthetic attribute (G7) | Each product | 0.80 or more in base and in every sealed scenario, with 400 or more applicants per group; the planted-bias candidate is blocked | The planted-bias candidate gets through |
| 6 | Injected attacks (section 9) | Both together | Fraud loss of $10 or less per $1,000 disbursed; 90% or more of ring members and takeovers stopped before payout; 80% or more of fake-payroll accounts get no limit; 2% or fewer honest users wrongly refused by our own controls | Fraud loss over $30 per $1,000 |
| 7 | User benefit, from paired runs with the product on and off | Each product | Bank overdraft fees avoided ÷ our fees paid, in dollars: 1.0 or more. Pulls that leave the end-of-day balance below $0: 0.5% of pulls or fewer | Ratio under 0.5; or over 2% of pulls |
| 8 | Guardrail (U7) | Shared | 99% of answers in under 50 ms at 100 requests a second; 0 disbursements while a block applies or the entitlement is missing or expired | None: a miss is a defect |
| 9 | Ledger: the ledger, the mock rail's statement and the synthetic accounts, with failures injected (section 5) | Shared | $0.00 difference at the end of every simulated day; 0 double payouts | None: a miss is a defect |
| 10 | Decision records: 1,000 sampled decisions rebuilt from their stored inputs | Shared | 100% give the same limit, action and reasons | None: a miss is a defect |

Each product gets its own verdict.

| Verdict | When | What we do |
|---|---|---|
| CONTINUE | Every row for that product holds, and so do the shared rows | The product stays on in the app |
| KILL | A KILL cell is met | The product is switched off. A decision record says which part failed: the payroll checks, the rules, the model, the limit policy or the simulator's assumptions. The ledger, the mock rail and the simulators stay |
| In between | Neither | One 4-week retry for that product, judged no earlier than 2027-07-06, on new gate seeds and a new sealed pack. Rules, models and policy may change. A second in-between result is a KILL |
| Defect | Rows 8–10 miss | Fixed, and the evaluation rerun with the candidate still frozen. It does not use up the retry |

| Overdraft cover | Earned-wage advance | Stage D |
|---|---|---|
| CONTINUE | Any | Its gate opens (below) |
| KILL | CONTINUE or in between | Stays closed: the memo builds its shortfall cover from this model. The advance follows its own verdict. You choose: a new memo for cover, or a re-plan of Stage D without it |
| KILL | KILL | Stays closed. Next comes a new memo |
| In between | Any | Waits for cover's retry |

**Why these lines.**

- Row 3 binds; rows 1 and 2 are floors. At $25 the fee leaves $0.50 after cost, so the
  first step breaks even only under 1.9% defaults: the limit policy has to earn its way up
  (7.5). Reach stops a pass by lending to almost nobody. The interval rule stops a pass on
  a handful of events.
- Whether a flat limit could pass depends on which debits count as card payments (7.1's
  table; decision 3). Broad: a flat cover limit loses 9.4% to 11.5% of principal, so row 2
  fails. Narrow: a flat $50 meets rows 1–3 on the point estimate, on 3 unpaid episodes. If
  that survives the closed loop, item 2 raises the lines.
- Row 4 gates a ratio, not ECE. At default rates of 2% to 5%, an ECE line of 0.02 passes a
  model that says 3% where 5% default. A decile of 400 disbursements holds only 8 to 20
  defaults, so the slices are read on their intervals.
- Row 6's $10 is not yet checked against what the caps allow. Never-pay users, ladder
  climbers and dispute abuse cannot be seen before the first payout (section 9). Rough
  estimate at the base assumptions: $6 to $17 per $1,000, depending on how much is
  disbursed per user. Step 15 computes the floor the caps allow; the line is confirmed or
  moved then.

**How this gates Stage D.** The plans index gates Stage D (account and debit card,
mock-first) on "simulated advance economics work". Proposal: Stage D
([stage-d-bank-account.md](stage-d-bank-account.md)) may start when all three hold.

1. Overdraft cover's verdict is CONTINUE.
2. A default model (the gradient-boosted model, or the logistic model under U8), not the
   rules, set cover's limits in the evaluation and passed its release checks (7.4).
3. The simulator card, the model cards and the limitation statement are current, because
   Stage D inherits both the models and their limits.

Stage C hands Stage D:

- the ledger and the rail interface;
- the entitlement store and the guardrail;
- both default models, the limit policy and their cards;
- the simulators, the sealed packs and the stress report;
- the measured simulated numbers: contribution and disbursements per user per month, loss
  by limit step, approval rates by group.

## 3. Scope
- **In:**
  - Overdraft cover: limits of $25–100 in $25 steps. Triggered when a card payment would
    take the linked synthetic account below $0. It pays only the gap. Repaid from the next
    deposit (U1).
  - Earned-wage advance: limits from $25 in $25 steps, capped at $200 in code and at 50% of
    the wages earned since the last payday (U1). Asked for by the user. Repaid on the next
    payday (G5). The ladder ends where the training log ends (7.5).
  - One default model and one limit per product, both starting at $25 (memo: a low cap of
    $25–100). One open advance and one open cover episode per user. One fee list for
    everyone, shown upfront, never compounding.
  - Mock money: `services/ledger` and `services/payments`, against a mock rail with instant
    transfers, ACH (bank transfer) and debit-card push and pull, and their failures,
    returns and disputes.
  - The simulators in 7.1.
  - Underwriting: cold start in three stages (C1), payroll checks (U5), rules before labels,
    a logistic and a monotone gradient-boosted model per product (U8), a limit ladder with
    capped exploration (U2–U4), a guardrail that answers in under 50 ms (U7).
  - Reason codes (U12), a fairness check on the true synthetic group attribute (U6),
    decision records, model cards (U17), a review queue with simulated analysts (O6), loss
    curves by origination week (O5).
  - Product screens in the Stage B app.
- **Out (explicitly):**

| Out of Stage C | Picked up by |
|---|---|
| Real users, real money, legal sign-off, licensing, a real payments partner | Nobody: there are no real users (decision 0003) |
| An account and debit card of our own; cover inside that account; early direct deposit | Stage D, mock-first (its plan) |
| Scoring card authorizations in under 50 ms (R1–R8); card-testing attacks; the card-network simulator (ML-S11); in-house fraud models | Stage D. Stage C uses rules and a simulated identity provider (memo: fraud ML is bought first) |
| Sandbox integrations with payments or identity vendors | Optional in Stage D (its decision 6), unless decision 6 here brings one forward |
| Limits against income that is not payroll, such as freelance client payments | Decision 16. Replays report what such limits would have done |
| Cover for bills pulled by a payee (U1 triggers cover on card payments only); earned wages from employer or timesheet data; cover above $100; advances above $200; two open advances at once | Not planned |
| Interest, late fees, rollovers, a price that depends on the user | Never. The memo says "never compounding" and that the model sets the limit, not the price. No interest, late fee or rollover is this plan's rule (decision 9) |
| A sequence model as the decision maker (U9); LLMs that decide, set limits or write reasons | Never. A sequence score may enter the hybrid only if decision 17 says yes |
| Anything built before the gate | Only step 1, a document |

- **Limitations:**
  - Demand, retention, real unit economics and real fraud cannot be measured without real
    people. None of them is a gate (decision 0003).
  - The models learn the simulator's assumptions. Held-out scenarios and stress tests show
    how they hold up when those assumptions shift. Performance on real people is untested.
    Fee, cost, behaviour, attack rates and analyst accuracy are inputs we wrote, so results
    are reported across ranges, never as one number (ML-S17).
  - Every report, card and ops page carries the platform's fixed sentence: "Measured on
    synthetic data (dataset `<id>`). It shows the model handles our generator. It says
    nothing about real people."

## 4. Product
The customer is a synthetic user. Scripted customers in `services/simulator` press the
buttons through the same pages and endpoints a person would use (Stage B, section 4).
Viewers watch through "view as", read-only. Every screen carries the banner "Demo — fake
customers, fake money, not a real bank."

**Overdraft cover**

1. **Opt in, once,** from the home screen or a shortfall alert. The terms: "If a card
   payment would take your account below $0, we cover the gap, up to your limit. You repay
   it from your next deposit, plus $1.50 for each $25 covered or part of it. No interest.
   No late fees." Then a simulated identity check and permission to collect.
2. **The limit is shown,** with "why this limit" beside it.
3. **Covered.** "We covered $18.40 at the grocery store. We will collect $19.90, fee
   included, from your next deposit, expected Friday."
4. **Not covered.** "A card payment took your account below $0 by $41.30. We could not
   cover it: your cover limit is $25." The payment goes through on the bank's own terms.

**Earned-wage advance**

1. **Ask,** from a shortfall alert or the home screen: "You have earned about $310 since
   your last payday. You can take up to $75 of it now."
2. **Offer,** on one screen: amount in $25 steps, fee, total to repay, the payday it is
   collected on, how fast the money arrives, and "why this limit". "Get $50. Repay $53 on
   your next payday, expected Friday. No interest. No late fees."
3. **Money arrives** by simulated ACH in 1–3 business days, or on a debit card the same day.

**Both products**

1. **Repayment.** A reminder the day before the expected deposit. Collected when the deposit
   lands and the balance covers it, with a receipt. "Repay now" works at any time. If the
   deposit is late, we wait. No fee.
2. **Limits move.** Up: "Repaid on time. Your advance limit is now $75." Down, slowly: "Your
   last pay was lower than usual. Your advance limit is now $75, down from $100. It may go
   to $50 after your next payday." Never straight to $0 (U3).
3. **Reasons.** Up to 4 specific reasons in fixed plain words, whenever a limit is below the
   top tier or the answer is no (7.6).
4. **If repayment fails.** One plain message: what happened, that there is no fee, how to
   repay. Nothing new is offered while a repayment is overdue.
5. **Ops view** (owner only): ledger, reconciliation status, loss curves, loss ceilings, the
   decision record behind any decision, the review queue, the fairness report, the
   simulated date, the kill switch.

If decision 2 picks a tip instead of a fee, the offer shows the tip choice with $0 selected.

## 5. Architecture
**Folders** (layout from [decision 0001](../decisions/0001-repository-layout.md)):

| Folder | New? | Job in Stage C |
|---|---|---|
| `ml/src/shortfall_ml/sim/`, `ml/configs/sim/` | Extended (Stage B creates them) | The closed-loop world, the simulators of 7.1, the assumption and scenario files |
| `services/simulator/` | Extended (Stage B's decision 6) | The outside world: the synthetic bank, the mock rail, the simulated identity provider, scripted customers |
| `services/ledger/` | New, in decision 0001 | Double-entry, append-only record of every simulated cent (rule 3) |
| `services/payments/` | New, in decision 0001 | The `RailClient` interface, payment states, the guardrail (U7), the repayment job, the kill switch |
| `services/onboarding/` | New, in decision 0001 | Opt-in and consent, the `IdentityClient` interface, device signals, velocity rules |
| `services/audit/` | New, in decision 0001 | Append-only decision records, overrides and review cases |
| `services/pipeline/`, `services/api/` | Extended | The underwriting worker, training jobs and the `simulate` command; product screens and the ops view |
| `ml/src/shortfall_ml/underwriting/` | New | Cold-start stage, payroll checks, rules, default models, limit policy, reason codes, fairness |
| `ml/configs/underwriting/`, `ml/model_cards/` | New (ML-C3; rule 4) | A feature table per model, the reason text table, policy settings; a card per model version and one for the simulators |

If Stage B's decision 6 goes the other way, the mocks sit behind their service's interface
instead. `services/cards` waits for Stage D. Step 6 switches on the commented-out
`/services/ledger/` and `/services/payments/` lines in `.github/CODEOWNERS` (rule 5).

**Two paths (U7, U15).** A model never runs while a payment waits.

| | Slow path | Fast path |
|---|---|---|
| What | The underwriting worker in `services/pipeline` | The guardrail in `services/payments` |
| When | Every simulated day after the nightly job, and after each deposit, repayment or returned payment | When a card payment would take the account below $0, or a user confirms an advance |
| Does | Cold-start stage, payroll checks, rules or default model, limit choice, reason codes | Reads the entitlement and the block list; answers yes or no |
| Writes | One entitlement per user and product (limit, reasons, versions, expiry 48 hours later) and one decision record | The payment, its ledger entry, a guardrail record |
| Time | Target: 1 second per account at p99 (ML-C5) | Under 50 ms. No model, no SHAP, no outside call |
| On failure | No new entitlement. The old one runs out | Any error or timeout means no |

The guardrail says no when:

- the entitlement is missing or expired;
- the amount is above the headroom: the limit less what is owed, and the caps in section 9;
- the kill switch is on, or a velocity rule is hit;
- a block applies (U7). Blocks: a change of password, email, phone or device in the last 24
  hours; a returned repayment in the last 30 days; a dispute, until a reviewer clears it;
  a repayment overdue; a shared-use hit waiting for review.

A request repeated with the same trace id is answered once (G2). The cover trigger comes
from the synthetic bank, which we wrote: a real linked bank would not ask us. In Stage D
our own authorization path makes the same call.

**One simulated day.** The simulation is not a second system: it runs the app's own nightly
job, decision code, guardrail, mock rail and ledger, once per simulated day.

```
ml/sim world, one simulated day at a time -----> truth tables (schema "sim"),
        |                                        read only by evaluation jobs
        v
services/simulator: synthetic bank | mock rail | identity provider | scripted customers
        | transactions, through        ^ pushes, pulls,     | card payment would go below
        v Stage B's feed               | returns, disputes  v $0, or an advance is confirmed
services/pipeline: nightly job         |        FAST PATH: services/payments guardrail
        v SLOW PATH                    |        entitlement + blocks -> yes or no
underwriting worker: stage -> checks   |             | yes                | no
  -> rules or model -> limit -> reasons +---- payment + ledger entry   reasons shown
        +--> entitlements (read by the fast path)
        +--> services/audit: decision record

end of each simulated day: ledger = mock rail's statement = synthetic accounts
```

**How mock money moves.** The float is a made-up balance in the `cash` account. Timings and
failure rates are assumptions.

| Movement | Simulated rail | Timing | Notes |
|---|---|---|---|
| Cover out | Instant transfer to the linked synthetic account | Inside the card payment | Only the gap. One transfer per trace id |
| Advance out | ACH credit to the linked synthetic account | 1–3 business days | The default. At the shared alert threshold of 0.10, the Stage A simulation catches 93% of shortfalls 7 days ahead (standard synthetic data, 2026-12-08), so the slow rail can often arrive in time |
| Advance out | Push to debit card | Same day | Only to a card on the underwritten account. Token only (rule 1) |
| Repayment in | Debit-card pull | Answer at once | Used first when a card is on file. Can be disputed 15–45 days later |
| Repayment in | ACH debit | Settles in 1–3 business days | Can come back 1–5 business days after it looks settled; as unauthorized, up to 60 days |

**Collecting.**

1. Cover is due on the next deposit that is not our own money. An advance is due on the next
   payday of the verified pay source: at most 14 days away, since pay in the generator is
   weekly or two-weekly.
2. If pay stops, or is 3 or more days late, the advance falls due on the next deposit of any
   kind that is not our own money.
3. We pull on the first day such a deposit has posted and the balance is at least the
   repayment plus $10 (margin for data up to 1 day old). One pull covers amount and fee: by
   card if one is on file, else by ACH. Cover is collected before an advance.
4. A pull must never take the user below $0: that would cause the shortfall we exist to
   prevent. This rule wins over collecting. There is no blind pull: if the balance is
   unknown or the link is older than 24 hours, we ask the user to relink and wait.
5. If the deposit is late, we wait and check daily. Never: late fees, interest,
   compounding, or a fee for a failed pull. The memo says only "never compounding"; the
   rest is this plan's rule (decision 9).

| When repayment fails | What the system does | Ledger |
|---|---|---|
| Pull declined or returned for lack of money | Wait for the next deposit, then retry. At most 2 retries | Reverse the repayment entry |
| Pull returned: account closed or permission withdrawn | Stop pulling. Ask the user to repay by card or link a new account | Reverse |
| Pull returned as unauthorized, or disputed on the card | Stop pulling. Block new disbursements. Open a review case to type the loss (7.9) | Reverse; flag the user |
| Unpaid 30 days after the disbursement | Counted "not repaid": the models' label and the loss in section 2 | None |
| Unpaid 60 days after the disbursement | Write off. Stop pulling | Debit `losses`, credit the amount owed |
| Paid after write-off | Accept it. The user can start again at $25 | Recovery entry |

**Ledger.** `services/ledger` is the source of truth for the mock money: double-entry,
append-only, corrections by reversal (rule 3). Amounts are integer cents; the ML package's
float dollars (`ml/src/shortfall_ml/data/schema.py`) never share a field with it. Every
entry is marked as mock money (CO-C9). Accounts: `cash`, `in_transit` (sent or requested,
not final), `advances_owed` and `cover_owed` (one sub-account per user), `fee_income`,
`recoveries`, `losses`, `payment_costs`, `owner_funding`.

Posting rules: money out debits what the user owes (`advances_owed` or `cover_owed`). A
repayment pull credits it, and credits the fee to `fee_income`. Pushes and pulls sit in
`in_transit` until the rail settles them against `cash`. A failed push, a returned pull or
a dispute is a reversal. Day 60 moves what is still owed to `losses`; money paid later goes
to `recoveries`. The assumed variable cost is charged to `payment_costs`.

Invariants. Each is a test and, where possible, a database constraint:

- Every entry balances. The database refuses updates and deletes; a correction is a new
  entry that points at the one it reverses.
- An entry and the id of the payment event behind it form a unique pair, so a repeated
  event cannot post twice.
- Balances are sums of lines. What a user owes on a product is never below $0 and never
  above the limit in force when the money went out.
- Three-way reconciliation at the end of every simulated day: the ledger, the mock rail's
  own statement, and our lines in the synthetic accounts. A difference pauses new pushes
  until an entry explains it.

**Payments.** A payment moves through fixed states: created, submitted, settled, failed,
returned. Each change comes from a rail event and posts to the ledger exactly once. One kill
switch stops all pushes. `services/payments` reaches the rail only through `RailClient`,
whose one implementation talks to the mock rail. There is no production mode: start-up
refuses any host or key not on the list of mock and sandbox hosts, as Stage B's aggregator
client does. The mock rail keeps its own statement and injects failures on purpose, at base
rates that are assumptions:

- A push fails on a closed or wrong account (1% of pushes): reversal, nothing owed, the
  user is told.
- A pull is declined or returned whenever the true balance is short: the table above.
- A settled pull is returned as unauthorized, or disputed, up to 60 days later (disputers
  and dispute abuse; 7.1, section 9): both entries reversed, the user blocked, the label
  flipped (section 6).
- An event arrives twice (2% of events), out of order (1%), hours late (1%) or never
  (0.5%): one ledger entry per real event; reconciliation flags each gap and an entry
  closes it.
- A push times out after it was sent (0.5% of pushes): retry with the same key, no second
  payout.
- The rail is down for 6 hours, twice a simulated month: pushes wait or fail closed, cover
  is refused, pulls resume after.

**Three traps in today's code,** fixed in step 10a. Our own money lines get their own
payment type and are excluded from `detect_recurring`, which would read an advance every two
weeks as a pay stream, and from the history `simulate_forecast` draws "other flows" from.
So C1 and U5 never count them as pay. An open repayment enters the forecast as a known
debit.

**Vendors.** Decision 0003: vendors are used only in sandbox mode or replaced by simulators.
Bank data, database and hosting are Stage B's: its synthetic aggregator, Postgres and its
host. Simulation runs use one machine, and the repo's CI for small runs.

| Need | Choice | Why | Fallback |
|---|---|---|---|
| Money movement | Our own mock rail (recommended, decision 6) | Seeded and repeatable; failures can be injected on purpose | One payments or banking-as-a-service sandbox behind `RailClient`. None is chosen; terms and price are not checked |
| Identity, device and fraud signals | A simulated provider with stated accuracy (7.1) | Attacks can be injected with known answers | The sandbox of Socure, Alloy or Sardine (the memo's vendors). It returns set answers for test identities, so it tests our handling, not detection |

**Relation to the demo.** [demo-on-railway.md](demo-on-railway.md) phase 2 is mock money
movement on a double-entry, append-only ledger: the same money as Stage C's. Proposal
(decision 10): Stage C builds it once, and the demo's phase 2 becomes screens that show
Stage C's products and ledger for demo customers, with the banner on every page.

## 6. Data
**Sources.** All synthetic.

| Source | What it holds | Where it lives |
|---|---|---|
| The generator and the Stage C simulators, `sim-v1` | Users, transactions, events, attackers | Rebuilt from version, scenario file and seed; never committed. Every dataset has an id (ML-S13) |
| Truth tables: `labels_scenarios`, `labels_groups`, `labels_attacks`, `labels_outcomes`, `labels_counterfactual`; proposed here: `labels_traits`, `labels_pay` | Causes, the group attribute, attacks, every outcome with both of its dates, outcomes at limits not offered, hidden behaviour, true pay sources and wages earned | Postgres schema `sim`, with its own role (Stage B). A CI test fails if pipeline or modelling code imports the truth loader (ML-S14) |
| Stage B's event store and feature tables | What the system saw, day by day. Each transaction gains a channel (card, bank debit, transfer) and its order within the day | Postgres |

**Schema changes.** Each table has one owning service.

| Service | Tables | Notes |
|---|---|---|
| `services/ledger` | `accounts`, `journal_entries`, `journal_lines` | Integer cents. No updates, no deletes. User ids only |
| `services/payments` | `payment_methods`, `payments`, `payment_events`, `consents`, `blocks`, `guardrail_log` | Tokens only (rule 1). A consent keeps the screen version, time, amount and date (FR-C6) |
| `services/onboarding` | `identity_checks`, `device_checks`, `velocity_hits` | The simulated provider's reference, result and time |
| `services/pipeline` | `entitlements`, `payroll_checks`, `uw_vectors` | An entitlement is never updated: the newest unexpired row is in force. `uw_vectors` is the served feature vector (M4) |
| `services/audit` | `decisions`, `overrides`, `review_cases`, `review_labels` | Append-only |
| `services/api` | `advances`, `cover_episodes`, `cover_payments`, `limits` | Amount, fee, dates, state. Limit history with the policy version |

**Decision record.** One row per decision, written in the same step as the decision: no
record, no decision. The fields are CO-C7's and ML-C7's. Stage C adds each payroll check's
and rule's result; the score at each limit step, the target and the exploration flag; the
reference-sample id behind the reasons; the cause of any status message; velocity hits,
identity signals, the consent id and any override. The guardrail's record adds the amount
asked, the answer, the block that applied and the time taken. On unchanged days the worker
writes a short row that points at the last full record.

**Labels collected.**

| Label | How it is set | Arrives (G5) | Used for |
|---|---|---|---|
| Repaid in full within 30 days | The ledger shows $0 owed on that disbursement at day 30, counting only pulls that have not come back | Day 42 | The default models' target; kill/continue |
| Stand-in signals: identity check failed, first pull failed, payment returned, dispute opened | Payment and onboarding events | The day they happen | Monitoring and loss curves (O5). Never a training label |
| Late reversal: a pull returned as unauthorized, or disputed | Payment events | Up to 60 days after the pull | Re-labels the row when it arrives. Flips are counted in every report |
| Loss type: credit, first-party fraud, third-party fraud, unknown | Rules and simulated analysts (7.9) | After review | Fraud loss; how well the typing works |
| Limit offered, action taken, probability of that action | The limit-policy log | With the decision | Policy evaluation (ML-C8) |
| Outcome at every other limit step; what a refused user would have done; bank fee avoided | Replays and paired runs (G6). Truth only: training never sees it | — | Checks of exploration, the crediting rule and fairness; row 7 |
| Paid after day 30 | Ledger | When it happens | Recoveries; a 60-day view of loss |

**Rules.**

- **Label maturity (M3).** Matured at day 42 (section 2, item 6); younger disbursements are
  censored. An origination week enters training and reports whole, once its youngest
  disbursement is matured, so quick repayers are not over-counted. The platform's truth
  check must flag a planted pipeline that counts unmatured rows as repaid.
- **Training matches serving (M4).** Features are joined point in time. Training reads the
  vectors logged with each entitlement; 100% of them must equal the recomputed ones.
- **Class balance (M2).** Models train on the natural share of defaults. No SMOTE.

**Retention and deletion.** There is no personal data. A run can be rebuilt from dataset id,
scenario file and seed, so run data may be deleted at any time. The review keeps the run
reports: counts and rates with dataset id, simulator version, scenario and seed. Nothing
real enters git (rule 2), and the pre-commit guard stays on.

## 7. AI/ML
Shared machinery (feature tables, registry, calibration, the model-card template, the truth
checks) is in [cross-ml-platform.md](cross-ml-platform.md). Every result here is a result
inside the simulator. Gate numbers are stated once, in section 2's table.

**No labels at the start.** A default model needs repayment labels, and labels need
disbursements. So an open-loop replay first scores the rules on history, with no money
moved (7.1). Then payroll checks, rules and priors decide the first disbursements, at $25
and inside a loss budget, with a refusal slice so that labels do not come only from the
safest users (7.2, 7.3).

One training run, in simulated days: the rules decide on days 1–120. On day 121 the first
models are trained on matured origination weeks. Every release walks the rollout steps (O7):
shadow for 14 days (7 for later releases), 1% of users for 7 days, 10% for 7 days, then
everyone. Models are retrained every 30 days.

**Evaluation design, shared by every model below.** Sizes are start sizes; the 400-event
rule decides the final size.

| Set | Start size | Used for |
|---|---|---|
| Training | 10,000 users × 360 simulated days, traits drawn from the training ranges. Doubled until the open-seed loss rate moves by under 0.5 points | Fitting |
| Tuning seeds | 5,000 users × 270 days, base scenario | Everything fitted after training: calibration, cutoffs, hyperparameters, reference samples, the oracle's table |
| Open seeds | 5,000 users × 270 days per scenario: base, the generator's 8 scenarios, and 2 settings outside the training ranges (ML-S15, levels 4 and 5) | Release checks, the family comparison (U8), segment tables, the freeze checks. Nothing is fitted here |
| Gate seeds | The three held-out populations, the sealed pack (4 scenarios × 5,000 users and one attack variant) and the doubled-risk runs of section 2. `tipped` and `seasonal` users, never in training, tuning or priors, are reported alone (ML-S15, level 3) | Rows 1–7 in section 2 |
| Attack run | 400 episodes of each of F1–F7 among 5,000 honest users | Catch rates (section 9) |
| Cold-start run | Users linked with no history or one pay deposit, sized for 400 stage-1 cover episodes | The per-stage rows (C1, U11) |
| Twins | 1,000 users replayed under each value of the group attribute | Parity (U14) |

Tuning and open seeds follow the platform's hold-out rule 2: a number fitted on tuning seeds
is applied unchanged everywhere else. Models are chosen on what a real system could see,
never on the truth; every table shows both. Metrics are M1's (PR-AUC, recall at a fixed
false-decline rate, dollar-weighted recall, expected dollar loss, ECE), each with its count
and a 95% interval resampled by user. Accuracy and ROC-AUC are never headline numbers.
Leave-one-scenario-out and out-of-range results are reported, not gated.

Size estimate: about 0.4 disbursements per user-month, of which cover is about 0.05 (7.1's
replays and the take-up assumptions). Cover's sets are likely to need twice the start size.

**Replays (G6).** A sample of decisions is replayed on the tuning seeds, on the base
open-seed run and on each held-out population. A decision is a moment money could go out: a
card payment that would take the account below $0, or a moment the user would ask for an
advance. The world draws the wish to ask whether or not an offer exists. The user's world is
forked there, the limit is forced to each step, and each fork runs 42 days through the
world, guardrail, repayment job, mock rail and ledger. The sample is drawn by stratum, so
that each check rests on 400 or more decisions:

| Stratum | Sampled decisions | Steps forced | Feeds |
|---|---|---|---|
| Cover, limit granted | 400 per granted step: 1,600 | 4 | Crediting rule, one-step-up truth, replay value (7.5); "size matters" (7.1) |
| Cover, refused | 400 per group: 1,200 | 4 | Refused users' true default rate (7.4); the truth view (7.7) |
| Advance, limit granted | 400 per granted step: up to 3,200 | 8 | As for cover |
| Advance, refused | 400 per group: 1,200 | 8 | As for cover |
| No pay source (freelancers today) | 400 | $25 of cover only | The report for decision 16 |

That is up to 46,800 forks: about 2.0 million simulated user-days for each run that carries
them, against 1.35 million for its 5,000 users. Results are weighted back by each stratum's
sampling rate. A step with fewer than 400 decisions is taken whole and printed with its
count. ML-S6 asks for every decision; the sample is a compute choice (decision 14).

**Replay value** of a policy, per product = the mean over sampled decisions of the
contribution of the step the policy would offer in that logged state, read from that step's
fork. A refusal counts $0.00. It scores any policy on the same decisions with true outcomes.

**7.1 Simulators (ML-S3 to ML-S10)**

- Purpose: give every simulated disbursement an outcome that follows from the user's later
  cash flow, hidden behaviour and attacks; deliver it late, as a real one arrives (G5); and
  keep the truth where no model can read it (G6, G7).
- Why the generator alone is not enough. Measured on 2026-12-08 on the existing set (500
  accounts, 180 days, seed 42) with throwaway scripts; step 2 commits them as tests, and
  step 1's record will hold the full tables. The replays are open loop: nothing changes
  behaviour. For cover, every account gets one limit of $25/$50/$100, under two definitions
  of a card payment:

| Open loop: one flat cover limit | Broad: all everyday spending is by card (91.0% of debits) | Narrow: card-prefixed descriptions only (36.3%) |
|---|---|---|
| Cover episodes | 176/226/247 | 66/90/97 |
| Not repaid within 30 days | 7.5%/7.6%/8.2% | 4.6%/3.4%/4.2% |
| Principal lost ÷ principal covered | 9.8%/9.4%/11.5% | 3.0%/2.9%/4.6% |
| Bank fees avoided ÷ cover fees paid, in dollars | 3.0/4.2/3.3 | 3.0/3.6/3.0 |
| Contribution per episode at the stated fee and cost | −$0.87/−$1.39/−$3.19 | +$0.11/+$0.38/+$0.08 |

  - Broad: a flat limit loses money at every size. Narrow: it about breaks even, but on 3 or
    4 unpaid episodes, all of them freelancers'. Proposal: broad is the base, the narrow
    share a stress setting (decision 3).
  - Freelancers have no recurring pay stream (0 of 74 accounts), so a payday rule can never
    collect from them. Broad, at $50: they leave 12 of the 17 unpaid episodes; the other
    income types leave 5 of 182 (2.7%).
  - Advances are too easy: accounts with payroll could repay $25 to $200 at 96.6% or more of
    the points tested. And 3 to 20 unpaid episodes are nothing to train on. The closed
    loop, the behaviour below and scale are what Stage C adds.
- Inputs: the generator's personas, scenarios and settings (`ml/configs/synth.yaml`), Stage
  B's stepped world, the assumptions below, the mock rail's settings, a seed.
- Method: nine parts, built in steps 2 to 5b, 7b and 8. Each writes its truth to the `sim`
  schema (section 6).
  - The closed-loop world, on Stage B's stepped world (ML-S3; its decision 17).
  - Pay detail (G8, ML-S4). Causes and hidden traits (U16). The group attribute (G7, ML-S5).
  - Attack personas (G3, G4, ML-S8). The label simulator (G5, ML-S7). Forks (G6, ML-S6).
  - Simulated analysts (O6, ML-S9). The mock rail and the identity provider (ML-S10).

  Scenario shapes are the generator's. Stage C sets how often each starts and the behaviour
  it adds. Every value is an assumption (decision 3). Step 1's record lists each on its own
  row: base value, the range drawn in training, source. The base values other sections
  lean on:
  - Take-up: 80% of users opt in to cover; 60% ask for an advance in a week when a shortfall
    is 7 days away; habit askers (10%) take all that is on offer.
  - Repayment: walkers (2% of users) move their pay away before repaying, more often the
    more is owed; blockers (5%) withdraw permission when a pull would leave under $50;
    disputers (0.5%) dispute a settled pull.
  - Attackers: 3% of users who opt in. Fake payroll differs from real in type, originator or
    amount pattern, tuned so that 5–50% pass the checks (ML-S4). Honest payroll keeps
    today's share of non-round amounts: 98.9% of 3,575 payroll deposits.
  - Honest look-alikes: 3% of pay sources are honest employers that pay by transfer; 3% of
    honest users share a device or a linked account; 2% change device or password in a
    month.
  - The identity provider flags 70% of made-up identities and 2% of honest users. Results
    are reported at 50%, 70%, 90% and at 1%, 2%, 5%.
  - Group tie: odds of groups B and C are 2× for gig, freelance and two-job users and for
    the lowest income third (swept from 1× to 8×).
  - Simulated analysts: 90% accurate; median 4 simulated hours per case; anchoring 10%; two
    analysts disagree on 10% of the cases both read.
- Reference policies (section 2, item 2). The harness runs each like any other policy.
  - Naive: $100 of cover and $200 of advance for everyone who opts in. Flat $50: for
    everyone who passes the knockouts.
  - Oracle. It reads the truth as of the decision day and nothing later: hidden traits, the
    attack persona, true pay sources and wages earned, scenarios already under way, the
    simulator's settings. A scenario that has not started is a future draw. Its default
    rate for a user, product and step is the rate among replays, on tuning seeds, of users
    in the same truth cell (trait, persona, income type, scenario under way, pay band,
    step). Cells with under 100 replays are pooled upward. It offers the step with the
    highest expected contribution, or none, inside the product rules and the 4% ceiling of
    7.5. It runs in the closed loop and is also scored on the replay sample.
  - Foresight ceiling. For each sampled decision it takes the step whose fork paid best, or
    none. It needs the forks, so it exists only on the replay sample: printed beside the
    oracle, never a check.
- Baseline it must beat: the open-loop generator above, which is too easy on advances and
  too small on cover to test anything.
- Metrics and targets: the acceptance checks at the freeze (step 15).
  - With both products off, the stepped world reproduces `synth.py` for seed 42 exactly.
  - The four reference policies land where section 2 says.
  - The oracle has no foresight: a future event planted in the truth tables does not change
    its choice.
  - Size matters: for the same users, the not-repaid rate at the top limit is at least 1.5
    times the rate at $25 (from replays). Otherwise the limit policy has nothing to learn.
  - With every control off, each attack persona gets paid in at least 90% of its attempts
    (cross-fraud-and-risk.md, persona rule 3).
  - No outcome can be read before its arrival date. The three-way reconciliation holds on
    every simulated day.
  - No tells: a small classifier cannot tell attackers or scenario accounts from the rest on
    data from before the attack or scenario starts (AUC 0.45–0.55; a diagnostic, ML-S16).
  - A failed check changes assumptions before the freeze, in the simulator card. Never after.
- Evaluation: the sets above. Stress sweeps move one factor at a time: each range in step
  1's record; the generator's spending ratio (0.75–1.02 of income after bills) moved by
  −0.05 to +0.10; the card share of debits, 36–91%; the fee at $1.00–2.50 per $25 and as one
  flat $3.00; the cost at $0.25–2.00. For each factor the report gives the breaking point:
  the level where contribution crosses $0.00 and where loss crosses 8%.
- Fails safely: the simulators have a version and a card (`ml/model_cards/simulator-v1.md`)
  that lists every assumption, its source ("our guess" unless stated) and what it cannot
  represent. Every result table names the dataset id. More simulated disbursements make a
  number steadier; they do not make it true.

**7.2 Cold start, payroll checks and earned wages (C1, C2, U5)**

- Purpose: decide who may hold any limit at all, before a model is asked, and how much of
  the next pay counts as earned.
- Inputs: Stage B's cold-start stage flag; each deposit's payment type, originator and
  amount; the originator list; repayment outcomes by originator.
- Method, part 1: cold start. Stage B's rule sets the stage; its forecast priors (C2) are
  used unchanged. For underwriting, a recurring transfer that review has cleared (part 2)
  also counts as a pay deposit.

| Cold-start stage | Overdraft cover | Earned-wage advance | Decided by |
|---|---|---|---|
| 0: no pay deposit seen | No limit | No limit | A fixed reason (`DEPOSIT_TENURE`) |
| 1: the first pay deposit seen | $25, if that deposit passes the checks that can run on one deposit | No limit: wages earned cannot be estimated from one deposit | A prior: the pooled default rate of first $25 cover episodes among training users of the same income type and pay band (20 peers or more, else the overall rate) |
| 2: two or more, rhythm confirmed | $25–100 | From $25, inside 50% of wages earned | The rules (7.3), then the default models (7.4) |

  An account with 30 or more days of history and no pay source gets `PAY_VERIFICATION`, not
  `DEPOSIT_TENURE`. Today that is every freelance account (decision 16).
- Method, part 2: four payroll checks before any limit (U5), on every pay source: a stream
  of deposits typed payroll, or three or more web or P2P transfers from one sender that fit
  Stage B's rhythm windows. An honest employer that pays by transfer looks like the second
  kind, and so does some fake payroll. A fail means no limit, with `PAY_VERIFICATION` for
  the first three checks and `EMPLOYER_COHORT` for the fourth. Unclear goes to the review
  queue (7.9): no limit until it is cleared.

| Check | Passes when | Fails when |
|---|---|---|
| Payment type | The deposits carry the payroll type | They are transfers from the user's own accounts. Unclear: any other recurring transfer; mixed types from one source |
| Originator | It is on the list of payroll processors and gig platforms | It is unlisted and pays two or more users who all share a device or a linked account. Unclear: any other unlisted originator |
| Amount pattern | Net amounts are not round and vary as pay does | Whole-dollar amounts in 3 or more of the last 4 pay deposits; or 90% or more of a deposit is transferred out within 2 days, 3 times running |
| Employer cohort | Users paid by the same originator default no more often than others | The cohort has 20 or more matured disbursements and defaults at more than twice the overall rate, beyond chance (the 90% interval's lower end is above that line). Skipped below 20 |

- Method, part 3: wages earned. Low estimate of the next net pay = the 10th percentile of
  the last 8 deposits from that pay source. Wages earned = low estimate × days since the
  last payday ÷ days in the pay cycle, at most one cycle, summed over verified pay sources.
  The advance on offer is the lower of the limit and 50% of wages earned, in $25 steps. It
  is an estimate from deposits: there is no employer or timesheet data. On the existing
  set, half of wages earned has a median of $127 and is above half of the wages truly
  earned on 17.0% of days (step 1's record; step 10b commits the test).
- Baseline it must beat: no checks, and a keyword rule (the description says "PAYROLL").
- Metrics and targets: row 6's fake-payroll and wrongly-refused lines. Also: 1% or fewer of
  honest users with a true pay source end with no limit because of the checks, review
  included. The amount on offer is above the wages truly earned in 2% of advances or fewer.
  At stage 1, actual ÷ expected dollar loss is between 0.80 and 1.25.
- Evaluation: open seeds and the attack run (400 fake-payroll episodes), at three settings
  of how much fake payroll differs from real. The cold-start run for the stage rows.
- Fails safely: a missing field makes a check unclear, never a pass. The cohort check can
  only remove limits. A stage that cannot be computed is stage 0.

**7.3 Rules before labels**

- Purpose: decide the first simulated limits before any repayment label exists. The
  knockouts stay for good; the soft rules are replaced by the models.
- Inputs: Stage B's daily features and its stored forecast (P10, P50 and P90 of the
  end-of-day balance for each of the next 14 days, and the 7- and 14-day chances); the
  cold-start stage; the payroll checks; the identity result; the user's history with us.
- Method:
  - Knockouts, each with a fixed reason: a payroll check failed (7.2's reasons); the
    identity check failed or is unclear (`IDENTITY_CHECK`); cold-start stage 0
    (`DEPOSIT_TENURE`); a repayment overdue, or unpaid after 30 days (`REPAYMENT_HISTORY`).
    A link not synced in 24 hours gives no new entitlement and a request to relink: a
    status message, not a reason code.
  - Soft rules, each with a fixed reason. Pay missed in 2 or more of the last 4 pay cycles
    (`INCOME_STABILITY`). Balance below $0 on more than 7 of the last 14 days
    (`CASH_CUSHION`). The forecast's P10 balance, on the day the next pay is expected, is
    under the limit plus $10 (`CASH_CUSHION`). Stage B stores percentiles and chances, not
    paths, so the rule reads a stored percentile.
  - Limits in this phase: $25 to start, one $25 step up per on-time repayment, capped at
    $100 for both products, and the step-down rule in 7.5.
  - Loss budget: 10% of the principal disbursed, per product: about $2.50 to $5 per label.
    When it is reached, new disbursements pause (section 9).
  - Refusal slice: 10% of soft-rule failures, picked at random, get $25, with the
    probability logged. U4 asks only for exploration of higher limits; this slice goes
    beyond it, so that labels do not come only from users the rules liked (decision 8).
- Baseline it must beat: $50 for everyone who passes the knockouts.
- Metrics and targets, on open seeds in the base scenario: loss inside the budget; a lower
  expected dollar loss than the $50 baseline for the same dollars disbursed; row 3's reach;
  the fairness check (7.7) passes.
- Evaluation: first the open-loop replay, as the rolling backtest in
  `ml/src/shortfall_ml/eval/backtest.py` does for forecasts. Then closed-loop runs.
- Fails safely: stale data or any service down means no entitlement, never a limit.

**7.4 Default models, one per product (U1, U2, U8–U11)**

- Purpose: the chance that a disbursement at a given offered limit is not repaid in full
  within 30 days (memo). One model for overdraft cover, one for the earned-wage advance.
  They replace the soft rules. The knockouts and payroll checks stay.
- Inputs: one feature table per model in `ml/configs/underwriting/`. The model's constraints
  and the reason buckets are built from it, never typed twice (ML-C3).

| Feature group | Features | Default risk moves (U10) | Reason bucket |
|---|---|---|---|
| Offered limit | The limit on offer; the limit ÷ the low estimate of the next pay | Up: never falls as the limit rises (U2) | `INCOME_LEVEL` |
| Pay level | Verified net pay per month | Down | `INCOME_LEVEL` |
| Pay stability | Variation of pay deposits and of the days between them; the latest pay against the median of the last 4 | Up | `INCOME_STABILITY` |
| Time since pay | Days since the last pay deposit | U-shaped: risk-ordered bins, checked on later months | `INCOME_STABILITY` |
| Deposit tenure | Days since the first pay deposit from this source; pay deposits seen | Down | `DEPOSIT_TENURE` |
| Cash cushion | Median and minimum balance over 7, 30 and 90 days | Down | `CASH_CUSHION` |
| Low-balance days | Days below $0 in the last 30; forecast chance of a shortfall in 7 and 14 days | Up | `CASH_CUSHION` |
| Overdraft history | Bank overdraft and NSF fees in the last 90 days | Up | `OVERDRAFT_HISTORY` |
| Bills load | Bills due before the next pay ÷ that pay; bills-to-income ratio | Up | `BILLS_LOAD` |
| Spending pace | Share of a pay spent within 3 days of it | Up | `SPENDING_PACE` |
| Repayment history | On-time repayments with us, per product (down). Late or returned repayments; the amount open on the other product (up) | Down, up | `REPAYMENT_HISTORY` |
| Calendar | Day of week, day of month | Unconstrained | Never emitted |

  Left out on purpose: the group attribute, everything in the truth tables, identity data,
  device data, merchant names as text, and the exploration flag.
- Method: the family ladder (U8, U9; ML-C2). Every training run fits the first two on the
  same data and prints one comparison table.
  1. Logistic regression on weight-of-evidence bins: the required baseline, and the
     fallback. Up to 6 risk-ordered bins per feature; each coefficient's sign fixed to the
     declared direction.
  2. Monotone gradient-boosted trees (LightGBM): the decision model. At most 25 features,
     depth 4 or less, constraints from the table, isotonic calibration fitted on tuning
     seeds (U11). Trained for a product only once it has 400 matured defaults; until then
     the logistic model is the candidate.
  3. Optional (decision 17): a small causal event-sequence model inside a hybrid. Its
     out-of-fold score is one more input with an "up" constraint, calibrated by temperature
     scaling. Kept only if the hybrid beats the gradient-boosted model alone. The score has
     no plain-words reason: if it is among the top 4 contributors for more than 10% of
     refusals, the hybrid does not ship.

  Training data: one row per matured disbursement (M3), with the vector as served (M4) and
  the limit on offer, at the natural share of defaults (M2). Refusal-slice rows are
  weighted by 1 ÷ their logged probability, so the set stands for all applicants.
- Baselines it must beat: the logistic model, and the rules of 7.3.
- Metrics and targets: the release checks, on open seeds.
  - Family comparison (U8): the gradient-boosted model beats the logistic model on
    dollar-weighted recall at a 10% false-decline rate by more than the 95% interval in the
    base scenario, and is not worse beyond the interval in any other. Otherwise the logistic
    model ships.
  - Against the rules and the oracle: with the value rule of 7.5, the model closes 30% or
    more of the gap in replay value between the rules and the oracle. In paired closed-loop
    runs it has a lower loss rate than the rules for the same or more dollars disbursed.
  - Calibration (U11): row 4's ratios, read as row 4 says. ECE is printed (M1).
  - Monotonicity (U10): 0 reversals in the sweep of 7.5.
  - No tells: a model given only generator artefacts (account id, simulated day,
    description formats) scores an AUC of 0.55 or less. Otherwise the labels leak.
  - The reason-code checks (7.6) and the fairness check (7.7) pass.
  - Independent validation: an agent that did not build the model reruns the evaluation from
    the dataset ids and gets the same table.
- Evaluation: the shared design above. Segment tables per income type, cold-start stage,
  scenario, and first against repeat use. The truth column uses replays: the true default
  rate of users who were refused.
- Fails safely: if the gradient-boosted model fails a check, the logistic model is the
  candidate. If that fails too, the rules keep deciding and the review says so. Live: a
  model error falls back to the logistic model; missing or stale features give no
  entitlement. A drift alarm on the score or the pay-stability features rolls back to the
  last version: one field in the registry. The caps, the knockouts and the loss ceilings
  sit outside the models.

**7.5 Limit choice, ladder and exploration (U2–U4)**

- Purpose: choose each user's limit per product, raise it as they repay, lower it gently
  when pay weakens, and learn about higher limits at a bounded cost (memo: bandit-style,
  limited by risk).
- Inputs: the default model's risk at each limit step; the fee list; the log of amounts
  drawn at each step; repayment history; the pay signals below.
- Method:
  1. **Value of a step (U2).** Value = fee on the expected draw × (1 − risk) − cost − risk ×
     expected draw. Expected draw = the limit × the share drawn at that step in the log
     (100% until a step has 200 draws). The fee follows the amount drawn, never the limit.
     The target is the step with the highest value.
  2. **Where the ladder ends.** The value rule offers a step only if the training log holds
     200 or more matured outcomes at it. Above that, only exploration reaches. For cover
     that is $100 at most. For the advance, a rough estimate per 10,000 training users:
     about 100 explorers hold $125 at a time and take about 0.5 advances a month each. So
     $125 passes 200 matured outcomes near day 310 and has about 280 by day 360. $150 to
     $200 have none. Step 14a prints the count per step. More training users raise it
     (decision 14).
  3. **Entry.** At $25 the value is often negative: $0.50 is left after cost. A new user
     starts at $25 when risk at $25 is at or below an entry cutoff, set on tuning seeds as
     the value that gives the highest contribution per user over 180 simulated days, then
     frozen. Later disbursements must repay the early ones; row 3 judges them together.
  4. **Ladder (U3).** Up: one $25 step per on-time repayment (paid in full within 3 days of
     the due date), never past the target. Down: when a pay deposit is 20% or more below
     the median of the last 4, or 2 or more days late, the target is recomputed. A lower
     target is reached over two pay cycles: half the gap, rounded down to a step, then the
     rest. A $25 limit is held one more cycle, with a notice, before it can end. A block or
     an overdue repayment is not a limit change: it stops new disbursements at once.
  5. **Portfolio loss ceiling (U2).** Per product, expected loss on open limits stays at or
     under 4% of expected draw. Near the ceiling, step-ups are refused, lowest value first.
     Past it, step-ups and exploration stop, with a status message (7.6).
  6. **Exploration (U4).** Up to 5% of users with a limit get one step above their target.
     The refusal slice of 7.3 goes on: 10% of users refused by a soft rule or the value
     rule get $25; never one who failed a payroll check or a knockout, or holds a block.
     Choices are random, with logged probabilities. A daily budget stops exploration once
     its added expected loss passes $5 per 1,000 applicants.
  7. **Crediting rule (U4).** In the per-step tallies, a repayment at a limit also counts as
     a repayment at every lower limit. It adds no rows to model training.
- Baselines it must beat: a fixed $25 limit that never rises, and the ladder alone (a step
  per on-time repayment, with no value rule).
- Metrics and targets: more dollars disbursed per user than the ladder alone at the same or
  a lower loss rate, and contribution per disbursement no lower. Loss per ladder climber
  (section 9, F3) no higher than under the ladder alone. Also:
  - No sawtooth (U10): a sweep on 1,000 sampled rows moves each constrained feature, and the
    offered limit, across its 1st–99th percentile. Risk never falls as the offered limit
    rises or a feature moves in its risky direction. The target limit never falls when a
    feature moves in its safe direction. 0 reversals, in CI. First fix: forbid interactions
    between the offered limit and other features (LightGBM's interaction constraints).
  - The crediting rule is true in 98% or more of replays. A smaller amount may not prevent a
    bank fee, so it can fail.
  - Exploration's estimate of the default rate one step up is within 1.5 points of the true
    rate, per product.
  - Policy-value estimates (clipped or self-normalized IPS, and doubly robust; ML-C8) hold
    the true value inside their 95% interval in at least 18 of 20 seeds.
- Evaluation: offline first, on logged decisions and probabilities. Then paired closed-loop
  runs: the same users and seed, policy against each baseline. Checks against the truth use
  the replay sample. Tests: the ceiling holds on every simulated day; no limit reaches $0
  at the first cycle; exploration stays inside its share and its budget.
- Fails safely: any error keeps the current limit. Missing data never raises a limit.
- The price is neither an input the model can change nor an output. A test fails the build
  if pricing code imports the underwriting package.

**7.6 Reason codes (U6, U12–U16)**

- Purpose: every time a limit is below the top tier or the answer is no, give the specific
  reasons in fixed plain words (memo, premise 4).
- Inputs: the failed rule or check, or the model's contributions for that user.
- Method: a rule or check refusal carries its own fixed reason. A model decision goes
  through the five-step pipeline in cross-compliance.md (CO-C2), with CO-C3's exclusions.
  Stage C's choices inside it:
  - Reference sample (its step 1): the 500 approved accounts whose risk is nearest the
    cutoff of the next tier up (the lowest tier, for a refusal). Its id is stored with the
    model version.
  - Gradient-boosted model: interventional TreeSHAP on the exact model version.
  - Logistic model: a feature's contribution = its coefficient × (the weight of evidence of
    the user's bin − the reference sample's mean weight of evidence). The contributions add
    up exactly to the gap in log-odds between the user and the reference sample.
  - Buckets (its step 2) come from the feature table in 7.4. The text (its step 5) is below.

| Bucket | Set by | Fixed text (draft; you approve each version, first at step 12) |
|---|---|---|
| `INCOME_STABILITY` | Both | "Your pay has been irregular or has dropped recently." |
| `INCOME_LEVEL` | Model | "This limit is high compared with your verified pay." |
| `CASH_CUSHION` | Both | "Your balance has been low or below $0 on recent days." |
| `OVERDRAFT_HISTORY` | Model | "Recent overdraft or returned-payment fees at your bank." |
| `BILLS_LOAD` | Model | "Bills due before your next pay are high compared with that pay." |
| `SPENDING_PACE` | Model | "Money has been leaving the account quickly after payday." |
| `REPAYMENT_HISTORY` | Both | "An earlier advance or cover was repaid late, came back, or is still open." |
| `DEPOSIT_TENURE` | Both | "We have seen too few pay deposits so far." |
| `PAY_VERIFICATION` | Rules | "We could not confirm regular pay from an employer in the linked account." |
| `EMPLOYER_COHORT` | Rules | "Advances to people paid by the same pay source have often gone unpaid." |
| `IDENTITY_CHECK` | Rules | "We could not confirm your identity." |
| `ACCOUNT_SECURITY` | Rules | "Your sign-in details or device changed recently." |
| `LIMIT_LADDER` | Rules | "Limits rise one step with each on-time repayment." |
| `EARNED_WAGES` | Rules | "You can take up to half of the wages you have earned since your last payday." |

  Status messages are not reason codes: a hold, a stale link, and a step-up stopped by the
  portfolio ceiling. The last reads "Limit increases are paused for everyone right now.
  Your limit stays at $75." The decision record stores the ceiling as the cause.
  Contributions are computed only in the underwriting worker, never on the fast path (U15).
- Baseline: none. A decision without specific reasons cannot ship.
- Metrics and targets. All must pass at every release, separately for the gradient-boosted
  model and for the logistic model, which is the fallback and may be the one that ships:
  - CO-C2's own tests: no model feature lacks a bucket; the same input gives the same
    reasons; a bucket whose values beat the approved median never appears.
  - Stability (U13; CO-C6): the top-4 codes of 1,000 accounts under 5 changes of ±2% to
    deposits have a mean Jaccard similarity of 0.8 or more; the 5th percentile is reported.
    For the logistic model, 200 of the 1,000 sit within 2% of a bin edge, where a small
    change can flip a code.
  - Parity (U14): CO-C5's twins and matched profiles, with its pass marks.
  - Faithfulness (U16), which only synthetic data allows. On single-cause cases the true
    cause's bucket is among the reasons shown in 90% or more, and is the top reason in 70%
    or more. Causes to buckets: `income_drop`, `job_loss` and `pay_delay` map to
    `INCOME_STABILITY`; `rent_increase`, `new_bill` and `bnpl` to `BILLS_LOAD`;
    `shock_cluster` to `CASH_CUSHION`; `cold_start` to `DEPOSIT_TENURE`; fake payroll to
    `PAY_VERIFICATION`; a made-up identity to `IDENTITY_CHECK`; takeover to
    `ACCOUNT_SECURITY`. Walkers, never-pay users and ladder climbers show no cause before
    their first default; they are reported apart.
- Evaluation: these run as tests on every release; results go on the model card (ML-C4).
- Fails safely: if reasons cannot be computed, no entitlement is written and the case goes
  to the review queue. A logistic model that fails these tests cannot be the fallback; the
  rules are.

**7.7 Fairness check on the synthetic group attribute (U6, U14; CO-C4)**

- Purpose: stop a release that gives one group limits much less often than another (memo:
  before every model release). The attribute is invented: this proves the method works and
  says nothing about any real group.
- Inputs: decisions, and the true group attribute from `labels_groups` (G7). It is never a
  model feature and never reaches a served vector or a decision record (CO-C3).
- Method: the check in cross-compliance.md (CO-C4): the approval-rate ratio on the true
  attribute, the same ratio for the average limit, the truth view and the proxy side
  report. Stage C sets who counts:
  - An applicant is a user who accepted a product's terms. Approval rate = the share of
    applicant-days, from cold-start stage 1 on, with a limit above $0 by the policy's own
    choice.
  - A limit held only through exploration counts as a refusal, here and in row 5. An
    explorer one step up counts at the target.
  - An account with 30 or more days of history and no pay source counts as refused: the
    rule that leaves freelancers out (decision 16) must show in the ratio.
- Baseline: the live version's ratio. A release may not lower it.
- Target: row 5's line (decision 5). The observed ratio is within 0.05 of the truth view,
  or the gap is explained in the card.
- Evaluation: before every release of the rules, a model or the limit policy, on open
  seeds; weekly on matured outcomes; at the review, on gate seeds and the sealed pack. The
  rules are checked first in step 12, on the open-loop replay, and again at the freeze.
  Three tests of the check itself:
  - A planted-bias candidate must be blocked. It adds a penalty on a made-up field that
    matches the group 90% of the time, sized to cut that group's approval rate to 0.70 of
    the others'. CO-C3's proxy screen must catch the same field.
  - With the group tie set to zero, an honest model must pass.
  - The tilt sweep (tie from 1× to 8×) reports where the real candidate drops under 0.80.
- Fails safely: a failed check blocks the release. Find the feature driving the gap, refit
  without it or with a constraint, and record the search in the model card. An override
  needs a decision record in `docs/decisions/`.
- Also reported: approval rates by income type. A ratio under 0.80 there needs a written
  reason in the card: the product is for irregular earners.

**7.8 LLM use.** As in Stage B, an LLM may reword an offer or a coaching tip from computed
numbers. It never approves, refuses, sets a limit, sets a price or writes a reason. Reasons
are fixed text from the table in 7.6. Stage B's evaluation suite gains Stage C cases: no
invented amounts, dates or fees.

**7.9 Review queue with simulated analysts (O6)**

- Purpose: put a reviewer where a rule or model is unsure, type each loss, and measure what
  the automatic decisions got wrong.
- Inputs: cases from five sources: unclear payroll checks; shared-use velocity hits; every
  disbursement unpaid at day 30, to be typed as credit, first-party fraud, third-party
  fraud or unknown; reasons that could not be computed; and an audit sample of 5% of
  automatic decisions, each read by two analysts.
- Method: cases are ranked by dollars (the limit or the amount owed) × uncertainty (how
  close the risk is to the cutoff; 1 for an unclear check) × the chance of acting in time
  (the share of the hold or pay cycle still ahead). Analysts see the evidence, not the
  model score.
- Baseline it must beat: first in, first out.
- Metrics and targets: more loss dollars typed correctly or avoided per 100 reviews than
  the baseline. 80% or more of the system's loss types match the truth. The audit sample's
  estimate of wrong refusals holds the true share inside its interval.
- Evaluation: the platform's review-queue drill (score shown against score hidden, with
  anchoring on), at analyst accuracy of 70%, 90% and 95%.
- Fails safely: a case not reviewed within 48 simulated hours takes the stricter outcome: no
  limit, or loss type "unknown". Analyst labels are stored apart from the truth, never
  change the ledger, and enter training only as loss types.

**7.10 Repayment timing**

- Purpose: pick the day to pull, so the pull works and never overdraws the user.
- Inputs: the synthetic account's transactions and balance, seen up to 1 day late
  (assumption); detected pay streams; the verified pay source.
- Method: a rule, not a model, and it reads no forecast: the collecting rule in section 5.
- Baseline it must beat: one pull on the due date.
- Metrics and targets: the first pull works for 85% or more of disbursements; row 7's line
  on pulls that leave the balance below $0.
- Evaluation: the open-loop replay first, then closed-loop runs on open seeds.
- Fails safely: balance unknown or link older than 24 hours means no pull and a relink
  request.

**Monitoring and rollout (O5, O7, O8).** Details are in cross-ml-platform.md.

- Rollout: shadow, 1%, 10%, then everyone, by user-id hash. Each step is gated on the
  worker's time per account and the guardrail's p99, on the change in the share of
  applicants with no limit (within 5 points of the live version), and on the fallback rate
  (under 1% of entitlements). Status lives in the registry, so rollback is one field. A
  rollback drill runs at every release.
- Loss curves: one table per origination week and product. The share with a failed first
  pull, a returned payment or a dispute by days 1, 3, 7 and 14, and the share unpaid at day
  30, by cold-start stage.
- Weekly, on matured outcomes: calibration, the fairness ratio, loss by limit step. Stage
  B's drift monitors gain the underwriting scores and features.

**Model cards (U17; ML-C1).** `ml/model_cards/` gets a card per version of the payroll
checks, the rules, each default model, the limit policy, repayment timing, the velocity
rules, the review-queue ranking and the simulators (rule 4), with the limitation sentence.
The registry refuses a release with an empty section.

## 8. Compliance and legal
Decision 0003 leaves these rules for a synthetic system. Shared detail is in
[cross-compliance.md](cross-compliance.md), CO-C1 to CO-C9 and "Model risk by stage".

| Rule | What it means in Stage C | Who checks, and when | Blocked until done |
|---|---|---|---|
| Clear demo labelling; no real personal data (decision 0003; rule 2; CO-A1, CO-C8, CO-C9) | The banner on every product screen and exported report. Ledger entries are marked mock money. No payment link or card form. Identities are made up; cards and accounts are tokens; no viewer types identity details | Tests and the guard in CI, on every commit; you, before each deploy | Merge; deploying any product screen (step 17) |
| Never imitate a real bank or brand (decision 0003; CO-A6) | The products are "overdraft cover" and "earned-wage advance". The mock rail, the lender on screens, and the payroll processors, gig platforms and employers carry made-up names | You, in review of steps 3a, 7b and 17 | Merging those steps |
| Vendor sandbox terms (CO-C1) | Only if decision 6 adds a sandbox: its terms are read and summarised, you accept them yourself, and the key lives in the host's secret store | You, before a sandbox key is created | Creating the key (step X2) |
| Reason codes (CO-C2, CO-C3) | Specific reasons for every refusal and every limit below the top tier (7.6). The group attribute, its proxies and operational flags are never a reason | You approve the bucket table and the wording at step 12, and each later version | Any rule or model deciding, even in simulation: the first closed-loop run (step 14a) |
| Fairness (CO-C4 to CO-C6) | The check on the true synthetic attribute before every release and weekly; reason-code parity and stability (7.6, 7.7) | An agent runs them; you sign. The rules: steps 12 and 15. Models and policy: steps 23 and 27b | That release. Product screens (step 17) wait for step 12 |
| Decision records (CO-C7) | One append-only record per decision; 1,000 rebuilt at every release (section 6) | Tests in CI from step 9; the rebuild at every release | The first simulated disbursement (step 14a) |
| Model risk, tier 1 | Both default models, the limit policy, the payroll checks, the rules, repayment timing and the velocity rules each get what cross-compliance.md lists for tier 1, from a registry row to a rollback drill. The review-queue ranking is tier 2 | The validating agent, then you, at every release; step 27b for the candidate | That release |
| Security review (section 9) | The injected attacks, the pause drills and the fault injection are rerun by an agent that built none of the controls | That agent, then me; you sign, at step 27a | The release candidate (step 27b) |
| Ledger and owner rules (decision 0001, rules 3 and 5) | Double-entry, append-only, corrections by reversal. `services/ledger`, `services/payments` and `docs/compliance` need an owner's review | Tests in CI; you, and a second reviewer once named (decision 11), on every PR | Merge |
| An honest test (section 2) | The simulator card is approved before the freeze. The sealed pack stays unopened until the review. Gate seeds are picked after the tag. Every result names its dataset id and carries the limitation sentence | You, at steps 15, 27b and 28 | Training; the release candidate; the review |

**Where the methods come from.** They are the methods regulated lenders use: SR 11-7 for
model risk management, and the adverse-action rules of ECOA (Reg B) and FCRA for reason
codes (requirements, section 3a). They are named only as the source. None of them applies to
a system with no customers. The reason wording, the 0.80 ratio and the parity numbers have
had no outside review.

## 9. Security and fraud
No real money can be stolen. Stage C's fraud work is to inject attacks and measure the
controls. The threats, velocity rules, vendors and loss labels are in
[cross-fraud-and-risk.md](cross-fraud-and-risk.md), FR-C1 to FR-C8. Each gets an injected
attack here. The attacker share and the identity provider's accuracy are settings in 7.1
(decision 4). Catch rates rest on 400 episodes per persona, from the attack run, and are
reported at the provider's three settings.

| # | Injected attack (share of attackers) | Threat | Control | Target |
|---|---|---|---|---|
| F1 | A made-up identity on a real-looking account takes both starting limits and never repays (25%) | FR-C1 | Identity check before the first disbursement. Name match with the linked account. Starting limits of $25 | Loss per identity that gets through: $50 at most |
| F2 | Never-pay: looks ordinary, moves pay away after the first disbursement (25%) | FR-C4 | Starting limits of $25. One open advance and one open cover episode. Nothing new while a repayment is overdue | Loss per user: $50 at most |
| F3 | Ladder climber: repays small amounts on time, then takes the top limits and leaves (10%) | FR-C4 | One step per on-time repayment; the value rule and the loss ceiling (7.5); caps of $100 and $200 | Loss per climber no higher than under the ladder alone |
| F4 | Ring: 5–20 users who share a device, a linked account or an IP address block (20%) | FR-C3 | Velocity rules; shared-use hits go to the review queue | Row 6 |
| F5 | Takeover soon after payday: a new device or a password reset on an honest user's login, then an advance to a new card within a day (10%) | FR-C2 | The guardrail's 24-hour block (U7). Payout only to the account that was underwritten. A one-time code | Row 6 |
| F6 | Inflated income: fake payroll that unlocks a limit and is cashed out, or money moved in circles between the user's own accounts (5%) | FR-C5 | Payroll checks before any limit (U5; 7.2). Transfers between a user's own accounts are not pay | Row 6 |
| F7 | Dispute abuse: repays, then disputes the pull as not agreed to (5%) | FR-C6 | Consent stored with the decision record. Block on the first dispute | 0 disbursements after a dispute |
| — | Fault injection: a bug sends money without bound; the identity provider is down or slow | FR-C7, FR-C8 | Caps in code; idempotency keys; fail closed | 0 cap breaches; 0 double payouts; 100% of first requests refused while the provider is down |

F2, F3 and F7 cannot be seen before the first payout. Caps bound them; nothing stops them.
The stress report gives the attacker share at which contribution turns negative. The sealed
pack adds one attack variant nobody building the controls has seen.

"Wrongly refused by our own controls" (row 6) counts honest users with a true pay source who
end with no limit, or a held one, because of the payroll checks, the velocity rules, a block
or a review hold. Reported apart, and not counted: the identity provider's own false flags
(an input, not a result), and freelancers, refused by a product rule (decision 16).

**Values this plan sets for items left open in cross-fraud-and-risk.md** (all proposals):

- History before a first limit: the cold-start stages (7.2), not a number of days.
- Caps in code on what is owed, per user: $100 on cover and $200 on advances. Both together:
  never more than 50% of the low estimate of the next pay. Raising a cap is an
  owner-reviewed change.
- Money out per day: a cap in code of $10 per applicant per day, on top of that file's
  pause line. It is reset at the freeze, once the harness has measured the base level.
- 1 user per debit-card token. At most 3 opt-ins per IP address per day.
- A request repeated with the same trace id counts once (G2).
- Settle first: a new disbursement only after the last repayment has settled.
- A shared-use hit holds the entitlement and opens a review case. It is not a final refusal.

**Automatic pauses.** These are the first rows of the alert playbook (O8). Each must trip in
a run built to trip it, and each tells you. Stage B's incident page (FR-B10) gains the kill
switch, which stops every simulated push.

| Alert | Automatic action |
|---|---|
| Rules phase: principal unpaid at 30 days passes 10% of principal disbursed, for a product | New disbursements of that product pause |
| Expected loss on open limits passes 4% of expected draw, for a product | Step-ups and exploration stop |
| Matured loss rate of the last 4 origination weeks is above 8%, for a product | New limits and step-ups pause |
| The day's exploration passes its budget | Exploration stops until the next simulated day |
| The first pull fails on more than 25% of the last 50 repayments due | New disbursements pause; pulls go on |
| The three-way reconciliation shows a difference no entry explains | All pushes pause until an entry explains it |
| 3 or more users linked by device, account or card are typed as fraud | The linked users' entitlements are held; review cases open |
| The identity provider is down or slow | No first disbursement for new users; repayments run as normal |
| Money out passes the daily pause line | Pushes pause until you release them |
| The worker is late and entitlements expire | The guardrail says no |

**Threats to the synthetic system itself.** The earlier stages' controls carry over
(cross-fraud-and-risk.md, FR-A1, FR-A6, FR-A7, FR-A9, FR-B2, FR-B12): the data guard, the
banner, the truth in its own schema, and start-up that refuses a production host or key, now
also in `RailClient` and `IdentityClient`. Stage C adds:

- The sealed pack sits on its own branch, written by a separate agent. The candidate's tag
  must be older than the merge and the seed pick.
- The database refuses updates and deletes on the ledger and on decision records, and a
  test tries both.
- Synthetic card and account tokens use a format the guard does not mistake for card
  numbers.

**Security review (step 27a).** An agent that built none of the controls reruns the attack
run at the three identity settings, trips every automatic pause and repeats the fault
injection. I then check every FR-C row against the code and the settings: each has a live
control, no production host or key can be configured, and the banner test passes. You sign
the report before the candidate is tagged.

## 10. Build steps
Owners: **me** is the assistant leading the build, **agent** is a coding sub-agent, **you**
is the founder. Sizes are estimates, in working days of one owner: S under half a day, M up
to 2 days, L 3 to 5 days. Anything larger has been split.

| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|
| 1 | `stage-c/assumptions`: a decision record in `docs/decisions/`: every simulator assumption on its own row (base, range, source), the open-loop tables behind 7.1, fee and cost, gate numbers, the card definition, mock or sandbox, what counts as pay | me drafts, you decide | M | — |
| 2 | `stage-c/sim-world`: the closed loop on Stage B's stepped world (ML-S3): our money in and out, card payments one by one in `synth.py`'s order, a channel on every debit, random numbers split by purpose. Tests: products off equals `synth.py` for seed 42; the open-loop numbers in 7.1 | agent | L | Gate in; Stage B's step 3 |
| 3a | `stage-c/sim-pay-detail`: made-up payroll processors and gig platforms, honest employers that pay by transfer, the history mix for C1 (G8; ML-S4); `labels_pay` | agent | M | 2 |
| 3b | `stage-c/sim-causes-and-groups`: scenario starts, hidden traits, take-up (U16); the group attribute, its tie and twins (G7; ML-S5); `labels_traits`, `labels_groups`; the import test | agent | L | 2 |
| 4 | `stage-c/sim-attackers`: F1–F7 (G3; ML-S8) with made-up identity and device attributes; honest sharing and device changes; `labels_attacks` | agent | L | 2 |
| 5a | `stage-c/sim-labels`: both dates on every outcome, late reversals (G5; ML-S7); simulated analysts (ML-S9) | agent | M | 2 |
| 5b | `stage-c/sim-forks`: copy a user's world at a decision and continue it with the limit forced (G6; ML-S6). Test: fork and main run share every draw until behaviour differs | agent | L | 2 |
| 6 | `stage-c/ledger-core`: `services/ledger` as in section 5: accounts, integer cents, append-only in the database, reversal, invariant tests; CODEOWNERS lines on | agent | L | Gate in |
| 7a | `stage-c/payments-core`: `RailClient`, payment states, posting rules for pushes and cover, idempotency keys, kill switch, the start-up check that refuses a production host | agent | L | 6 |
| 7b | `stage-c/mock-rail`: the mock rail in `services/simulator`: timings, declines, returns, disputes, its own statement, failure injection (ML-S10) | agent | L | 6; the `RailClient` interface, agreed on day 1 of 7a |
| 8 | `stage-c/onboarding-mock`: `services/onboarding`: opt-in and stored consent, `IdentityClient` and the simulated provider, device signals, velocity rules and their card | agent | L | 4 |
| 9 | `stage-c/decision-records`: `services/audit`: append-only decision and override records (CO-C7); the rebuild check (ML-C7) | agent | M | Gate in |
| 10a | `stage-c/entitlements`: the underwriting worker and entitlement store; cold-start stage (C1); served vectors logged (M4); the three code traps in section 5, each with a test | me | L | Stage B's features; 9 |
| 10b | `stage-c/payroll-checks`: the four checks (U5), the originator list, wages earned, the stage-1 prior; the earned-wage numbers in 7.2 as a test; the checks' card | me | L | 3a, 10a |
| 11 | `stage-c/guardrail`: the fast path (U7), the synthetic bank's call for cover, one answer per trace id (G2), the latency replay, the test that it imports no model or SHAP code (U15) | agent | M | 7a, 10a |
| 12 | `stage-c/rules-policy`: knockouts, soft rules, rules-phase ladder, loss budget, refusal slice (7.3); the bucket table and wording; the rules' fairness ratio on the open-loop replay; the rules' card | me; you approve the table, the wording and the ratio | L | 3b, 10b |
| 13 | `stage-c/repayment`: deposit detection, the collecting rule, pulls, retries, failed-repayment states, write-off, posting rules for pulls and returns, the three-way reconciliation job; the timing rule's card | agent | L | 7a, 7b |
| 14a | `stage-c/sim-harness`: the `simulate` command, one simulated day at a time through world, nightly job, worker, guardrail, payments, ledger and reconciliation; paired runs; dataset ids; the repeat-run test; run time measured on 100 users first | me | L | 2–13, except 5b |
| 14b | `stage-c/sim-eval`: M1 metrics with counts and intervals, censoring (M3), loss curves (O5); the replay sample and replay value; the reference policies and the foresight ceiling | me | L | 5b, 14a |
| 15 | `stage-c/sim-freeze`: the acceptance checks in 7.1, rerun until they pass; the fraud floor for row 6; the rules' fairness ratio in the closed loop; the simulator card; tag `sim-v1`; gate numbers final | me runs, you approve | L | 14b |
| 16 | `stage-c/sealed-scenarios`: four scenarios and one attack variant, on their own branch until step 28; each passes the oracle check | an agent that writes no model code; you check the rules | L | 15 |
| 17 | `stage-c/product-flows`: API and screens for section 4, each with the banner; scripted customers gain these actions | agent | L | 8, 11, 12, 13 |
| 18 | `stage-c/ops-view`: ledger, reconciliation status, loss curves, loss ceilings, decision-record viewer, fairness report, simulated date, kill switch | agent | M | 9, 13 |
| 19 | `stage-c/review-queue`: case table, ranking and its card, audit sample, loss typing (O6; 7.9) | agent | M | 5a, 9 |
| 20 | `stage-c/baseline-logistic`: the training set from served vectors and matured outcomes (M2–M4); the logistic model per product (U8); calibration on tuning seeds; the M1 table; fallback wiring | me | L | 15 |
| 21 | `stage-c/default-gbm`: feature tables (U10; ML-C3); monotone LightGBM per product, calibrated (U11); the family comparison (ML-C2); segment tables; model cards (U17) | me | L | 20 |
| 22 | `stage-c/reason-codes`: the reason pipeline for both model families (U12), in the worker only (U15); bucket, text and cause tables; the tests of 7.6 (ML-C4) | agent | L | 20, 21 |
| 23 | `stage-c/fairness-gate`: exclusion tests and proxy screen (CO-C3); the check as a release gate (CO-C4); parity (U14); the planted-bias and tie-zero tests | agent | M | 3b, 12, 22 |
| 24 | `stage-c/limit-policy`: value rule, entry cutoff, ladder, loss ceiling, exploration, crediting rule (U2–U4); the no-sawtooth sweep (U10); policy evaluation checked against replays (ML-C8); model card | me | L | 21 |
| 25 | `stage-c/rollout-and-monitoring`: rollout steps and gates in the registry (O7); weekly reports; playbook rows and their drills (O8); the rollback drill | agent | L | 18, 21 |
| 26 | `stage-c/stress-tests`: the one-factor sweeps and breaking-point report; leave-one-scenario-out and out-of-range runs | me | M | 21, 24 |
| 27a | `stage-c/security-review`: the review at the end of section 9, and its report | an agent that built none of the controls, then me; you sign | M | 8, 11, 13, 17, 25 |
| 27b | `stage-c/release-candidate`: the evaluation rerun from dataset ids; cards complete; tag `stage-c-rc1` | an agent that built no model; you approve | M | 19–26, 27a |
| 28 | `stage-c/exit-review`: you pick the gate seeds; the sealed branch is merged; one evaluation run; the kill/continue record in `docs/decisions/` | me drafts, you decide | M | 16, 27b |
| X1 | `stage-c/hybrid-sequence`: the sequence score inside the hybrid (U9) | me | L | Only if decision 17 says yes |
| X2 | `stage-c/sandbox-adapter`: one sandbox behind `RailClient` or `IdentityClient` | agent | M | Only if decision 6 says yes |

Each step is one branch and one PR. Step 1 is gate work and can start tomorrow: it is a
document. Steps 2–28 start at gate in. If decision 10 lets the demo's phase 2 go first, it
delivers steps 6, 7a and 7b under the demo plan, to the standard here.

**The 12-week fit.** Twelve weeks hold 60 working days. The critical path is
2→3a→10b→12→14a→14b→15 up to the freeze, then 20→21→24→26→27b→28. Scheduled with me and
three coding agents (estimate):

| Done by working day | At 4 days per L | At 5 days per L |
|---|---|---|
| Steps 2–13 merged | 16 | 20 |
| `sim-v1` frozen (step 15) | 28 | 35 |
| Candidate tagged (step 27b) | 44 | 54 |
| Review run done (step 28) | 46 | 56 |
| Spare, of 60 | 14 | 4 |

- It needs three coding agents at once until the freeze: one on the simulators, one on
  money (6, 7a, 7b, 13), one on the rest. Steps 2–13 are 56 owner-days at 4 days per L, 44
  of them agents'. With two agents the freeze slips from working day 28 to 32.
- I am on the path from step 10a to step 28: 40 of the 60 days at 4 days per L. A step of
  mine that overruns moves the freeze by as many days.
- The sealed-pack author and the two reviewing agents (16, 27a, 27b) are extra, by rule.
- Runs are compute, not owner-days. The spare days must also hold the training run and one
  full evaluation. Their run time is not known until step 14a (decision 14).

**Milestones** (targets, in calendar days; the gate is assumed to open on 2027-03-16):

| Day | Date | Milestone |
|---|---|---|
| 0 | 2027-03-16 | Gate in. Steps 2, 6 and 9 start |
| 28 | 2027-04-13 | Steps 2–13 merged. The harness has run 100 users end to end; its run time is measured |
| 42 | 2027-04-27 | **Checkpoint.** Step 15 done: `sim-v1` frozen, the four reference policies in. Last day a gate number may change. If the freeze is still open, the cut order applies that day |
| 49 | 2027-05-04 | The last freeze date that fits at 5 days per L. Past it, the review date moves by the days lost, in writing. The model work is never squeezed |
| 63 | 2027-05-18 | Steps 20 and 21: both default models through their release checks, or the logistic model ships |
| 77 | 2027-06-01 | Steps 22–27b: reason codes, the fairness gate and the limit policy in; rollout rehearsed, stress report done, security review signed, candidate tagged |
| 84 | 2027-06-08 | Step 28: the evaluation run and the review |

Cut order, first to last:

1. Step 18's decision-record viewer and fairness page. The reports stay as files.
2. Step 17's screens beyond the offer, the reasons and the repayment messages. Scripted
   customers use the API.
3. Runs that are reported and not gated: leave-one-scenario-out, out-of-range, the proxy
   side report, the review-queue drill at 70% and 95% accuracy.

Never cut: the freeze, the sealed pack, rows 8–10, reason codes, the fairness gate, the
security review. If one of them is at risk, the date moves.

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Money for disbursements, losses, legal work, licences, a payments partner | $0 | $0 | Decision 0003: no real money, users or vendor contracts |
| Compute for simulation runs. The sets in section 7 are about 40 million simulated user-days at the start sizes. Replays, reference policies, paired runs and stress sweeps bring a full pass to roughly 150–200 million (estimates; step 1's record has the sum) | $0 new | $0 new | Estimate: one machine and the repo's CI. Run time is not known. Stage A generates and backtests 4,000 accounts × 180 days in about 3 minutes with the reference pool (`cross-ml-platform.md`, costs), but the closed loop runs the pipeline every simulated day. Step 14a measures it; the budget is decision 14 |
| Hosting for the product screens | — | Not known | Stage B's host (its plan) |
| LightGBM, SHAP, scikit-learn | $0 | $0 | Open-source libraries; Stage B adds them to `ml/pyproject.toml` |
| A payments or identity sandbox, only if decision 6 says yes | Not known | Not known | Terms and price not checked |
| LLM calls | — | $0 new | No new LLM use beyond Stage B's |
| Your time | About 30 hours | — | Estimate, in hours: step 1's decisions 3; the freeze and the simulator card 4; the bucket table and wording 2; owner review of ledger, payments and compliance PRs 10; release sign-offs 3; the sealed-pack and security-review checks 3; the checkpoint 1; the exit review 4 |

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| The models learn the simulator, not the world, and one team writes both | A good score may only reflect our assumptions, or be passed by construction | The freeze before model code; a sealed pack from a separate agent; the reference policies; gate seeds picked after the tag; held-out income types; validation by an agent that built nothing. For real people: nothing in this project | Steps 15, 16, 27b |
| The oracle is a table built from replays: it could still see the future, or be too weak | The test that can fail proves nothing, or a fair simulator is rejected | The planted-future check; the foresight ceiling printed beside it; cells pooled only under 100 replays | Step 15 |
| The schedule fits 12 weeks only with three agents at once and 4 to 5 days per L, and run time is not measured | The review slips, or the model work is squeezed | The fit table (section 10); run time on 100 users at step 14a; the day-42 checkpoint and cut order; a moved date before a squeezed test (decision 18). Over the compute budget: thinner replay samples, then fewer users, never fewer scenarios | Days 28, 42, 49 |
| The behaviour assumptions have no data behind them: walkers 2%, blockers 5%, attackers 3%, take-up and the rest | Every dollar result moves with them | Your approval of each value (decision 3); the breaking-point report | Steps 1, 26 |
| Fee and cost decide the result ($0.50 is left after cost at $25), and the fee per $25 step departs from the memo's single flat fee | KILL or CONTINUE for a reason that is about the price list, not the models | Decision 2: keep it, or one flat fee with limits set by the ladder alone. The oracle check; the fee and cost sweeps | Steps 1, 15, 26 |
| Which debits count as card payments is our choice (7.1's table) | Cover volume changes 2.5-fold. A flat limit goes from losing 9% to 12% of principal to about breaking even | Decision 3; the middle policies at the freeze; the card-share sweep | Steps 1, 15 |
| In the open-loop replay cover is rare (0.02 to 0.08 episodes per account-month) and often only delays the bank's fee (12% to 30% of episodes avoid one) | Too few defaults for a gradient-boosted model: the logistic model may ship for cover (U8). Row 7 may fail | The 400-event rule and more users, inside the compute budget. Paired closed-loop runs; if the ratio is poor, grant cover only when the forecast says a deposit arrives before the limit runs out | Steps 14a, 15 |
| The advance log may end at $100 or $125 in a 360-day run (7.5) | Higher steps stay closed; the advance is judged on a short ladder | The count per step from step 14a; more training users (decision 14) | Steps 14a, 24 |
| Freelancers have no payroll (0 of 74 accounts), so U5 gives them no limit | The most irregular earners, 15% of synthetic users, get nothing | Decision 16; replays of a $25 cover limit for them | Steps 1, 15 |
| How `gen-v2` types gig payouts and freelance client payments is a Stage B proposal until its freeze: payroll for gig payouts, web or P2P for client payments | It decides who can hold a limit, and whether the payroll checks mean anything | Stage B's decision 11 and its freeze; decision 16 | Gate in |
| Forecast ranges on 2026-12-08, with fix 1: 0.82 on standard data, 0.73 on hard data, 0.35 on cold-start accounts (Stage A plan, 7.3, 8 development seeds). There, 41.3% of shortfalls are caught at the shared threshold of 0.10, against a 60% bar (53% at 0.05 on seed 1207 alone, 15 shortfalls). Freelance error was $814 at the Stage A tag | The P10 rule in 7.3 misjudges new and irregular earners. Stage B's rows 3 and 5 may fail and hold this gate shut | Stage B's rows 3 and 5 at its review | Gate in |
| The crediting rule (U4) may be false in a closed loop | Exploration credits repayments that would not have happened | Replays: true in 98% of cases or more, else the rule is narrowed | Step 24 |
| The wages-earned estimate is above half of the true figure on 17.0% of days (7.2) | The 50% share is thinner than it looks | The target in 7.2; a lower percentile if it is missed | Step 10b |
| No blind pull: a user who never relinks is never collected from (section 5) | Repayment falls where blockers are common | The blocker sweep, 0–15%; decision 9 | Step 26 |
| The group attribute is invented | The fairness ratio tests the method only; the tie decides the result | Decision 5; the tilt sweep; the planted-bias and tie-zero tests | Steps 3b, 23, 26 |
| The mock rail, the identity provider and the analysts fail or err only in the ways we wrote | Reliability, fraud and review-queue results cover our own lists | Your review of the failure list; results at three settings; a sandbox adapter if decision 6 says yes | Steps 7b, 8, 19 |
| Attackers who stay just under each rule are not among F1–F7 (cross-fraud-and-risk.md, persona rule 7) | Catch rates overstate the controls | That file's decision 11: a variant per rule in the open sets and the sealed pack | Step 15 |
| One owner reviews every ledger, payments and compliance change | An unreviewed ledger bug | Decision 11 | Before step 6 merges |
| Stage D's plan quotes this one: gate lines, assumption values, step and decision numbers. A revision of either leaves stale quotes. Its account and authorization path must also fit the entitlement and the rail interface | Stage D is planned on numbers that no longer exist; rework at Stage D | Stage D's quotes are re-read against sections 2, 3, 5 and 7.1 here after every revision. The hand-off list in section 2 is the contract | Before Stage D's plan is agreed; again at its gate in |

## 13. Decisions needed from you
Each decision names the step that needs it.

- [ ] **1.** Section 2's gate numbers and test rules, including the reach floor, the reading
  rule, the four reference policies, one 4-week retry, a verdict per product, and Stage D
  opening on overdraft cover's verdict. Needed by step 1; final at step 15.
- [ ] **2.** Fee and cost (section 1): $1.50 for each $25 drawn or part of it, and $1.00 per
  disbursement. Or one flat fee, or a tip. Needed by step 1.
- [ ] **3.** The simulator's assumptions (7.1; step 1's record); which debits count as card
  payments (proposal: all everyday spending); your approval of the freeze. Needed by step
  1, and step 15 for the freeze.
- [ ] **4.** Attack personas: the seven kinds, their mix, and 3% of users who opt in. Needed
  by step 4.
- [ ] **5.** The synthetic group attribute: 3 values, a tie of 2×, the 0.80 threshold with
  400 applicants per group. The gate reads the true attribute; the 80%-accurate proxy is a
  side report only. Needed by step 3b.
- [ ] **6.** Mock only (recommended), or also one sandbox adapter: for payments, for
  identity (Socure, Alloy or Sardine), or both. Needed by step 7a.
- [ ] **7.** The product rules in section 3: limits, $25 steps, caps, and offers with a
  shortfall alert and on demand. Needed by step 2.
- [ ] **8.** Exploration (7.5): the 10% refusal slice, which goes beyond U4; one step up for
  up to 5% of users; the daily budget. `cross-ml-platform.md` lists the same decision; 0%
  is allowed. Needed by step 12.
- [x] **9.** Unpaid amounts (section 5): no late fees, interest, rollovers or fee for a
  failed pull; at most 2 retries; no blind pull; write-off at day 60. The memo says only
  "never compounding"; the rest is this plan's rule. **Decided 2026-12-09:** as written. The
  no-fees rule has no exceptions: it covers rollovers and failed pulls as well as late
  fees and interest. Needed by step 13.
- [ ] **10.** The demo's phase 2 shows Stage C's ledger and builds none of its own. May it
  deliver steps 6, 7a and 7b before Stage C's gate? Needed before that phase starts.
- [ ] **11.** A second reviewer for ledger, payments and compliance paths: who. Needed
  before step 6 merges.
- [ ] **12.** Name Stage B's rows 5 and 11 in this stage's gate in. Needed by Stage B's
  freeze, its day 21.
- [ ] **13.** The sealed pack: a separate agent writes it under section 2's rules, and
  nobody building the models reads the branch before the review. Needed by step 16.
- [ ] **14.** Sizes and compute: section 7's start sizes; replays for a sample of decisions;
  more training users if the advance log should reach past $125. Needed by step 14a. Then
  a budget for a full evaluation, once step 14a has measured the run time: needed by step
  15.
- [ ] **15.** Write the review and retry dates into section 2 the day the gate opens.
  Needed at gate in.
- [ ] **16.** Income that is not payroll. Proposal, on Stage B's typing (its decision 11):
  gig-platform payouts count as pay; freelance client payments do not, so freelancers hold
  no limit and replays report what $25 of cover would have done for them. Or a cover-only
  path for them. Needed by step 1.
- [ ] **17.** The optional sequence model inside the hybrid (U9): not in Stage C
  (recommended; memo premise 3), or step X1 once the gradient-boosted model has stopped
  improving. Needed by step 21.
- [ ] **18.** The schedule in section 10: three coding agents at once until the freeze, the
  day-42 checkpoint, the cut order, and a moved review date before a squeezed test. Needed
  at gate in.
