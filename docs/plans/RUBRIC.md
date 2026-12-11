# Rubric for stage plans

Date: 2026-12-08 · Status: agreed

Every plan in `docs/plans/` is scored against this rubric by a reviewer who did not write it.
A plan **passes** when its weighted score is **above 8.0 out of 10** and **no criterion scores
below 6**. A plan that fails goes back to its writer with the reviewer's specific fixes, then it
is scored again. After three rounds without passing, it comes to the founder with the open gaps.

## Criteria

| # | Criterion | Weight | 10 looks like | 5 looks like |
|---|---|---|---|---|
| 1 | **Gates and kill test** | 15% | Gate in names the previous stage's exit test. Kill/continue has a date, a number that can fail, and the action for each outcome. | A goal with no date, or a number nobody could miss. |
| 2 | **Grounded and accurate** | 15% | Every fact traces to the memo, the existing docs or the code. Unknowns are open questions and estimates are labelled. Nothing contradicts the memo. | Invented prices, rules or results, stated as settled. |
| 3 | **ML and AI rigor** | 15% | Each model has inputs, method, the baseline it must beat, metrics with targets, the evaluation design (backtest or holdout, segment review), and how it fails safely. LLMs only explain computed numbers. | "Train a model", with no baseline or target. |
| 4 | **Buildable** | 10% | Steps are in order, each one branch and PR, with an owner, a size and dependencies. Someone could start step 1 tomorrow. | A list of topics, not steps. |
| 5 | **Specific** | 10% | Numbers with units, named services and folders (matching decision 0001), named vendors with a fallback. | Adjectives instead of numbers. |
| 6 | **Compliance and security** | 10% | The rules that apply, who reviews and when, and what is blocked until each review is done. Threats are matched to controls. Links to the cross files instead of repeating them. | "Ensure compliance." |
| 7 | **Risks and open questions** | 10% | Each one has its impact, what would settle it, and by when. The decisions needed from the founder are listed as tasks. | Risks without answers. |
| 8 | **Scope discipline** | 5% | Out-of-scope items are explicit and point to the stage that picks them up. Nothing is built ahead of its gate. | Later-stage work crammed in. |
| 9 | **Consistent with the other plans** | 5% | Gates, numbers and names match the neighbouring stages and the cross files. No duplicated sections. | Contradicts another plan. |
| 10 | **Readable** | 5% | Follows the template's 13 sections. Leads with the point. Short sentences, plain words, tables where things are compared. | Long prose, sections missing. |

Cross-cutting files (`cross-*.md`) are scored on the same criteria. Criterion 1 is read as
"each part says which stage gate turns it on", and criterion 4 as "each part has its simplest
working version and the trigger to upgrade it".

## Score record

| Plan | Round | Score | Lowest criterion | Result |
|---|---|---|---|---|
| stage-a-concierge-forecasts.md | 1 | 8.35 | Buildable (7) | PASS; re-baselining on main |
| stage-b-forecast-app.md | 1 | 8.75 | Buildable, Compliance, Readable (8) | PASS; revising |
| stage-b-forecast-app.md | 2 | 8.65 | Readable (7) | PASS; rebased on Stage A as built, reviewer fixes applied |
| stage-c-micro-advances.md | 1 | 8.1 | Readable (7) | PASS; revising |
| stage-d-bank-account.md | 1 | 8.3 | Readable (7) | PASS; revising for staleness and fixes |
| cross-compliance.md | 1 | 8.35 | Buildable (7.5) | PASS; revising |
| cross-fraud-and-risk.md | 1 | 8.5 | Buildable (7.5) | PASS; revising |
| cross-ml-platform.md | 1 | 8.4 | Readable (7) | PASS; revising |
