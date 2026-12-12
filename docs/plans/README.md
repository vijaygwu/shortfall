# Plans: every stage, one markdown file each

Date: 2026-12-08 · Status: draft — the plan for writing the plans

**All users are synthetic**, permanently: there will never be real users ([decision 0003](../decisions/0003-synthetic-users-only.md)). Gates are measured on synthetic data; demand cannot be tested and is out of scope.

Every stage gets its own file in `docs/plans/`, written from one template so each
answers the same questions. Each stage starts only when the stage before it passes its
gate. The plans are what we agree on before building; the decision records in
`docs/decisions/` capture the choices made along the way.

## Files

| File | Stage | Gate to start | Status |
|---|---|---|---|
| `_template.md` | — | — | written |
| `stage-a-concierge-forecasts.md` | A: synthetic pilot, weekly forecasts on held-out synthetic personas | none | draft, scored (round 1). ML done (`stage-a-v0.1`); pilot not started |
| `demo-on-railway.md` | Demo: fake customers, for showing people | none | built; not deployed |
| `demo-deploy.md` | Run sheet: first demo deploy on Railway, 2026-12-19 | the `stage-a-v0.2` tag | planned |
| `stage-b-forecast-app.md` | B: app with synthetic linked accounts | A: synthetic gates (at least 60% of shortfalls caught, at most 1 false alarm per user per month) | draft, scored (round 1); revised 2026-12-10 against Stage A as built, for round 2 |
| `stage-c-micro-advances.md` | C: simulated small cash advances | B: synthetic gates and 1,000+ synthetic user-months | draft, scored (round 1) |
| `stage-d-bank-account.md` | D: account and debit card, mock-first (vendor sandboxes at most) | C: simulated advance economics work | draft, scored (round 1) |
| `cross-fraud-and-risk.md` | All stages: threats to the deployed system and its build, the data rules the repo enforces, attack personas and their controls, how fraud controls are measured on injected attacks | — | draft, scored (round 1) |
| `cross-compliance.md` | All stages: demo labelling, never imitating a real bank or brand, no real personal data, vendor sandbox terms, fair-lending and model-risk methods practised on synthetic data | — | draft, scored (round 1) |
| `cross-ml-platform.md` | All stages: the synthetic data platform (generator, simulators, truth tables, dataset ids, hold-out design), features, training, registry, monitoring, model cards | — | draft, scored (round 1) |

`stage-a-forecast.md` is superseded by `stage-a-concierge-forecasts.md`, which adds a
synthetic pilot and the kill/continue review on 2026-12-22. The old note stays in the folder
until the Stage A review record removes it (that plan's step 13 and decision 10).

## Template (every stage file has these sections)

1. **Goal**: one sentence, and the number that shows it worked.
2. **Gate in / gate out**: what must be true to start, and the kill/continue test (a date and a number).
3. **Scope**: what is in, and what is explicitly not.
4. **Product**: what the customer sees and does.
5. **Architecture**: services and folders added (layout from decision 0001), data flow, vendors.
6. **Data**: sources, schema changes, labels collected, retention.
7. **AI/ML**: each model with its inputs, method, baseline, metrics, targets and backtest design. LLM use is limited to explaining computed numbers.
8. **Compliance and legal**: rules that apply, reviews needed, and what is blocked until those reviews happen.
9. **Security and fraud**: threats at this stage and the controls for them.
10. **Build steps**: numbered, each one a branch or PR, with an owner (me, an agent or you) and a size.
11. **Costs**: vendors, hosting, legal, as rough monthly and one-time numbers.
12. **Risks and open questions**: each one with what would settle it.
13. **Decisions needed from you**: listed, so nothing waits silently.

## How they get written

1. Write `_template.md` and this index (me).
2. Rewrite Stage A in the template, adding the pilot half (me). It has the most facts and sets the standard.
3. Draft B, C and D in parallel, one agent per stage. Each works from the memo, the template and the Stage A file.
4. Draft the three cross-cutting files (me), pulling the shared parts out of B to D so they aren't repeated.
5. Consistency pass (me): gates line up, numbers match the memo, each stage's folders match decision 0001, open questions are collected into one list.
6. Commit to a `docs/plans` branch and open a PR. Then refresh the shared page to link every file.

Facts come from the memo, the Stage A results and the code. Anything not yet known
(vendor prices, state rules, dates past Stage A) is written as an open question, not a
guess.
