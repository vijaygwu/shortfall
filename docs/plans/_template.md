# Plan: <stage name>

Date: YYYY-MM-DD · Status: draft | agreed | in progress | done | killed

<Lead: one or two sentences — what this stage proves or delivers, and the number that says it worked.>

## 1. Goal
One sentence, plus the single metric (with target) that shows it worked.

## 2. Gate in / gate out
- **Gate in:** what must be true before this stage starts (link the previous stage's exit test).
- **Kill / continue:** a date and a falsifiable number. What we do on each outcome.

## 3. Scope
- **In:** …
- **Out (explicitly):** … (and which later stage picks it up, if any)

## 4. Product
What the customer sees and does, step by step. Screens or messages, in plain words.

## 5. Architecture
Services and folders added (layout from `docs/decisions/0001-repository-layout.md`), data flow
from source to customer, vendors (each with why and the fallback). A diagram if it branches.

## 6. Data
Sources, schema changes, labels collected (and how), retention and deletion.

## 7. AI/ML
For each model: purpose · inputs/features · method · baseline it must beat · metrics and
targets · evaluation design (backtest, holdout, segment review) · how it fails safely.
LLMs only explain computed numbers; they never make decisions or invent figures.

## 8. Compliance and legal
Rules that apply, reviews needed (who, when), what is blocked until each review is done.
Details shared across stages live in `cross-compliance.md`; link, don't repeat.

## 9. Security and fraud
Threats at this stage and the controls. Shared detail lives in `cross-fraud-and-risk.md`.

## 10. Build steps
| # | Step | Owner (me / agent / you) | Size (S/M/L) | Depends on |
|---|---|---|---|---|

Each step is one branch and one PR.

## 11. Costs
| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|

## 12. Risks and open questions
| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|

## 13. Decisions needed from you
- [ ] …
