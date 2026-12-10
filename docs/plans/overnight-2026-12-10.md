# Plan: overnight work, 2026-12-09 night to 2026-12-10 morning (about 8 hours)

Date: 2026-12-09 · Owner: agent · Status: proposed

All users are synthetic, permanently. Nothing goes to Railway. No real bank or company
names in anything written.

## What is waiting for you (not done overnight)

- **PR #14 (step 9a):** CI passed. It needs "accepted on Table A" from you, plus a yes or
  no on the change to decision 4(b): the reference dates are fixed in the config, and
  `run.py` refuses dates outside 2026-06-01 to 2026-11-27. I will not merge it.
- **Decisions due 2026-12-10:** 1, 3 and 6 (section 13). Steps 3, 4, 7 and 10 wait on
  them, so they are not started.

## Work, in order

Each step is one branch, committed locally with its tests and its plan doc in
`docs/plans/`. **Without your OK below, nothing is pushed and no PR is opened.**

| # | Step (Stage A plan, section 10) | Branch, based on | Why now | Done when |
|---|---|---|---|---|
| 1 | **Step 2: export writers.** `data/exporters.py`, one writer per layout the importer reads (`L1`–`L7`), full and partial files. No bank name in any header, file name, test or record; the account-number column is written empty | `ml/exporters`, from `main` | Can't be cut and needs no decision. Steps 4, 6 and 10 wait on it, and it was due on 12-10 | 60 generated accounts × 7 layouts come back equal to the cent through the importer |
| 2 | **Step 6: payment-app layout.** Cleanup rules match the descriptions the importer rebuilds, so all 7 layouts give one message. A test pins the merged refresh fix (a late-posting row is kept) | `ml/payment-layout`, from `ml/exporters` | Needs only step 2 | One account through all 7 layouts gives one message |
| 3 | **Step 8: lost-pay rule.** `scheduled_flows` stops scheduling a pay stream once it is overdue by more than one period plus its tolerance | `ml/lost-pay`, from `ml/one-pool` | Can be cut (the deadline is 12-16), and it is the plan's most likely reason for missing the date. It is measured against 9a's Table A | On Table A, mean error after a job loss is below ETS's ($677 vs $631) and no row that passes T1 or T2 starts failing. If not, I record what was tried and stop: no tuning against the gate |
| 4 | **Faster tests** (if time is left). The test suite builds the reference calibration once per session, in parallel, rather than once per test file | `ml/test-speed`, from `ml/one-pool` | CI's test job went from 10½ to 14 minutes | Same tests, same results, and a shorter CI run, measured |

## Rules for the night

- No merges, Railway changes, tags or decisions. I won't print Table B for any step
  that hasn't been accepted.
- A step that changes the forecast (step 8) gets a before-and-after Table A, and its
  acceptance is left for you.
- If a step's test can't be made to pass, or the step misses its bar, I stop that step,
  write down what happened and move to the next one. I don't work around a failing
  check.
- I don't spawn agents or run any multi-agent workflow.
- In the morning: one summary listing each branch, its tests, its numbers and what
  needs you.

## The OK I am asking for

"Push each branch and open its PR once its tests pass locally; no merges." Without it,
the branches stay local and you get the list in the morning.
