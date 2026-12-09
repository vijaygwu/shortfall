# Requirements: production risk ML

Date: 2026-12-08 · Status: agreed

These requirements come from a review of how a production risk-ML system for an
irregular-income neobank is designed and run. Treat it as an engineering checklist; it
says nothing about any one company's internals. All users are synthetic
([decision 0003](../decisions/0003-synthetic-users-only.md)), so every requirement is met
with simulated data. No product or brand names of real banks are used; we say "overdraft
cover" and "earned-wage advance".

## 1. Generator: card authorizations, attackers and late labels (cross-ml-platform)

| ID | Requirement |
|---|---|
| G1 | An authorization event stream timestamped to the second: amount, merchant category, card-present or online, device, merchant. |
| G2 | Card-network duplicate retries (same trace ID). Velocity counts must not double-count them. |
| G3 | Attack personas: card-testing bursts (15–20 attempts in about 2 seconds), account takeover soon after payday, fake payroll deposits that unlock advances and then cash out, and fraud rings that share devices and accounts. |
| G4 | Realistic rarity: fraud at about 0.1–0.5% of authorizations, configurable. |
| G5 | Late labels: each outcome carries an arrival date. Chargebacks arrive after 15–45 days, advance repayment or default after the next payday plus a grace period. Faster stand-in signals come first: failed verification, card freeze, dispute, returned payment, network fraud alert. |
| G6 | True outcomes for actions not taken: the simulator records what would have happened if a declined authorization had been approved, or if a limit had been higher. This is used to check exploration and policy-evaluation methods against the truth. |
| G7 | A true protected-group attribute on each synthetic user, used only for fairness testing and never as a model feature. |
| G8 | Payroll realism: payment type (payroll vs. web or P2P), payroll processor originator, and non-round net amounts, so that fake payroll can be told apart from real payroll. |

## 2. Metrics for rare events (cross-ml-platform)

| ID | Requirement |
|---|---|
| M1 | Fraud and underwriting report PR-AUC, recall at a fixed false-decline rate, dollar-weighted recall, expected dollar loss and calibration error (ECE). Accuracy and ROC-AUC are never headline metrics. |
| M2 | Train on the natural class balance, or downsample with a log-odds correction. No SMOTE: it breaks calibration. |
| M3 | Training and evaluation respect label maturity. Unmatured outcomes are censored, never counted as negatives. |
| M4 | Point-in-time feature joins keyed on event time, and the served feature vector logged with each decision ("log-and-wait"), so that training matches serving. |

## 3. Underwriting: two products (stage C)

| ID | Requirement |
|---|---|
| U1 | **Overdraft cover:** triggered when a card payment would overdraw the account; small limit; repaid from the next deposit. **Earned-wage advance:** requested by the user; capped at a share of wages already earned. Separate risks, models and limits. |
| U2 | Default risk is monotonic (never decreasing) in the offered limit, using monotone constraints in the GBM. The chosen limit maximizes expected margin minus expected loss, within a portfolio loss ceiling. |
| U3 | A limit ladder: it starts low, steps up after each on-time repayment, and steps down gradually over two cycles when pay falls or arrives late. It never drops straight to zero. |
| U4 | Capped exploration of higher limits under a daily loss budget. A repayment at a given limit also counts as a repayment at every lower limit. |
| U5 | Payroll checks before any limit: payment type, originator, amount pattern, and employer-cohort repayment. |
| U6 | Every decision has SHAP reason codes in plain words and a full decision record. Disparate-impact checks use G7. |
| U7 | A synchronous guardrail at disbursement (<50 ms) that reads a precomputed entitlement and blocks it after a recent device or password reset, a returned payment or a dispute. |

## 3a. Underwriting models and reason codes (stage C, cross-ml-platform)

These are the methods regulated lenders use: SR 11-7 model risk management and the
adverse-action rules of ECOA (Reg B) and FCRA. With no real customers, no regulation
applies. We build to that standard anyway, on synthetic data.

**Model families.** Every underwriting model is compared against the same ladder, and the
comparison goes in its model card.

| Family | Role | Monotonicity | Latency | Audit burden |
|---|---|---|---|---|
| Logistic regression on weight-of-evidence bins, with signed coefficients | Required baseline, and the fallback | Exact | <0.5 ms | Lowest |
| Monotone-constrained GBM (LightGBM) | The decision model | Exact, per feature | ~1–4 ms | Moderate |
| Small causal event-sequence model over raw deposits, spending, balances and repayments | Optional, and only inside the hybrid (U9) | Not native | ~10–35 ms, runs asynchronously | Highest |

| ID | Requirement |
|---|---|
| U8 | The GBM must beat the logistic baseline on held-out synthetic scenarios (M1 metrics). If it doesn't, the logistic model ships. A sequence model is added only if the hybrid beats the GBM alone. |
| U9 | **Hybrid, never a raw sequence model as the decision maker.** The sequence model's out-of-fold risk score enters the monotone GBM as one input with a positive monotone constraint, alongside auditable cash-flow features: deposit tenure, cash cushion, prior on-time repayments. |
| U10 | **Monotonicity is declared and tested.** Every feature has a stated direction (up, down or unconstrained) in config. A test sweeps each constrained feature and fails on any reversal: no "sawtooth" where higher verified income lowers the limit. U-shaped features, such as hours since deposit, become risk-ordered bins validated out-of-time, or are left unconstrained with an explicit note. |
| U11 | **Calibration:** isotonic or Platt scaling for the GBM, and temperature scaling for any sequence model. Reliability is checked by segment and by cold-start stage. |

**Reason codes.** These are produced every time a limit is lower than the top tier or an
advance is refused.

| ID | Requirement |
|---|---|
| U12 | **Five-step pipeline:** (1) interventional TreeSHAP against a reference sample of approved accounts near the cutoff of the tier offered, not the whole training set; (2) features summed into fixed reason buckets using SHAP additivity, with one mapping table such as `INCOME_STABILITY` ← deposit CV, interval variance, latest change; (3) keep only buckets that push risk up, and drop any whose raw values are not on the adverse side of the approved-cohort median; (4) never emit protected attributes, proxies or operational flags (experiment cohort, missing enrichment); (5) rank by size, take the top 1–4, and map them to fixed plain-English text stored on the decision record. |
| U13 | **Stability:** the top-4 codes for an account barely change under small input perturbations (±2% on deposits). Measured as Jaccard similarity; target ≥0.8 (a proposal). |
| U14 | **Parity:** for synthetic accounts with matched cash-flow profiles in different groups (G7), check the reason-code distribution as well as approval rates. |
| U15 | **Latency:** TreeSHAP runs in the asynchronous underwriting worker and is stored with the precomputed entitlement (U7). KernelSHAP never runs on a synchronous path. |
| U16 | **Faithfulness, which only synthetic data allows:** the generator knows why each account struggles (scenario labels such as `income_drop` or `job_loss`, and the attack personas). Check that the top reason code matches the true cause, for example `INCOME_STABILITY` after an income drop, and report the match rate. |
| U17 | **Model-risk documentation:** each model card covers conceptual soundness, data, the monotonicity table, the family comparison (U8), outcomes analysis on held-out scenarios, reason-code stability, parity and faithfulness, and the monitoring plan (section 6). |

## 4. Cold start in three stages (stage B forecasts and stage C underwriting)

| ID | Requirement |
|---|---|
| C1 | Stage 0: no payroll seen yet. Stage 1: first deposit seen. Stage 2: two or more deposits, with cadence confirmed. Each stage has its own model or prior, and it is reported separately. |
| C2 | Until the account reaches stage 2, the forecast borrows pooled priors from similar synthetic accounts. This fixes today's cold-start result: 41.3% of shortfalls caught at the shared 0.10 threshold, on 189 shortfalls over 8 development seeds (Stage A plan, 7.3). Small rows mislead: the 20% first quoted here rested on 15 shortfalls on one seed, before fix 1 (cross-ml-platform, "Scale"). |

## 5. Real-time authorization scoring (stage D)

| ID | Requirement |
|---|---|
| R1 | Approve, step-up verification or decline, under 50 ms at p99, with a budget for each step: ingress, rules, feature lookup, model, policy. |
| R2 | Rules first (block lists, hard caps). Then features fetched in parallel by entity, the model, and a policy that picks the action from expected loss (probability × amount) and context. |
| R3 | Burst velocity counters (10 s to 5 min) are read and incremented atomically on the hot path, de-duplicated on the network trace ID. Longer windows are updated asynchronously. |
| R4 | Fallback ladder: the full model, then a model using only the request's own fields, then rules. Rules approve low-dollar card-present transactions and step up verification for high-risk online ones. |
| R5 | Explicit flags for missing features, plus training with whole feature groups masked, so that a timeout never reads as "low risk". |
| R6 | No retries on the hot path. Deadlines propagate, circuit breakers recover with jitter, and a short-lived local cache holds hot merchant features. |
| R7 | Capped exploration in the uncertain middle band only, with logged probabilities. Policy evaluation uses clipped or self-normalized IPS and doubly robust estimators, checked against G6. |
| R8 | A load test that replays synthetic authorizations at 1,000 and 10,000 per second and must hold the 50 ms p99. |

## 6. Monitoring, review and rollout (cross-ml-platform)

| ID | Requirement |
|---|---|
| O1 | Three cadences: minutes (latency, fallback rate, missing-value rate, action rates), hours (drift, score shift, fast stand-in labels) and weeks (matured outcomes, calibration, fairness). |
| O2 | Drift metrics: PSI for binned features and scores, Jensen-Shannon for categories, Wasserstein for heavy-tailed amounts. Each is weighted by the feature's SHAP importance, to avoid alert fatigue. |
| O3 | Data-integrity alerts (spikes in missing values, zeros or timeouts) are kept separate from genuine behaviour drift. |
| O4 | Drift is checked by segment: card-present vs. online, high-risk merchant categories, cold-start stages. |
| O5 | Loss and fraud curves by origination week, compared at days 1, 3, 7, 14 and 30. |
| O6 | A human review queue ranked by dollars × uncertainty × chance of acting in time. It includes an audit sample of 5–10% of automatic decisions, shows reviewers the evidence but not the model score, and measures agreement between reviewers. |
| O7 | Rollout goes shadow mode, then 1%, 10%, then 100%. Each step is gated on p99 latency, the change in decline rate and fallback rate. Rollback is one config change. |
| O8 | A playbook for each alert: what is automatically frozen or tightened, and who is told. |

## 7. Everything is synthetic or simulated

Every requirement above is met with synthetic data and simulators. There are no real
users, no real vendors in the loop and no real reviewers.

| Real-world thing | How we simulate it |
|---|---|
| Members and their money | The generator's personas and scenarios, plus the attack personas (G3) |
| Card network and authorizations | A card-network simulator that emits authorization requests, duplicate retries, timeouts and network fraud alerts on a simulated clock |
| Payroll processors and payment types | Synthetic originators and payment-type codes in the generator (G8); fake payroll comes from the attack personas |
| Chargebacks, disputes, returned payments | A label simulator that resolves each outcome after a sampled delay (G5) |
| What would have happened otherwise | The simulator's known true outcome for every action not taken (G6) |
| Human reviewers | Simulated analysts with configurable accuracy, speed, disagreement and anchoring bias. These test the queue design (O6) and how analyst labels feed back into training |
| Protected groups | A synthetic attribute assigned at generation (G7) |
| Production traffic and load | Replayed synthetic authorizations (R8) |
| Partner bank, payments rails, KYC | Mock services, or vendor sandboxes at most; never live accounts |

## Not required

- Production scale (10 million daily users). We prove the latency budget with load tests instead.
- Partner-bank, charter or regulatory-exam processes: there are no real customers.
- Sequence models as the decision maker. They appear only inside the hybrid (U9), and only if the hybrid beats the GBM alone (U8).
