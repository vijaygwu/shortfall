# Plan: Demo neobank on Railway

Date: 2026-12-08 · Status: built and on `main` (PR #2); not deployed yet. First deploy planned
for 2026-12-19, after the `stage-a-v0.2` tag: [demo-deploy.md](demo-deploy.md)

## What it is
A banking app that works well on phones, shown to people with a shared password. Every page
carries the banner **"Demo — fake customers, fake money, not a real bank."** Only demo
customers: nothing real ever goes on Railway. No other bank's name or branding.

## Decisions
- Scope: forecasts first. Mock money movement (transfers, a ledger) is phase 2.
- Access: one shared demo password, stored in a Railway variable.

## How it works
- Each demo customer's history is generated to run about 90 days past today, and only
  transactions up to the demo date ("today") are shown.
- A daily job moves "today" forward one day and reruns the Stage A forecasts. When the
  generated data is about to run out, it starts over with a fresh set of customers.

## Services
| Service | Role |
|---|---|
| web | FastAPI with server-rendered pages: customer picker, home, forecast chart, alert, insights, ops view |
| daily-cron | `shortfall-demo daily`: moves the demo date forward and refreshes forecasts |
| Postgres | Railway's Postgres service; tables are created from `services/demo/src/shortfall_demo/db.py` |

## Build steps
1. Smaller runtime Docker image, plus a separate dev image with Jupyter — infra agent
2. Database tables, read queries, settings, CLI skeleton — done (`47c868a`)
3. Creating demo customers, the demo date, the daily job, model metrics — jobs agent
4. Web app with the password gate and banner — web agent
5. Ops view showing the backtest numbers — web agent
6. Railway config for each service — infra agent
7. CI with a throwaway Postgres — infra agent
8. README section and decision record 0002 — infra agent
9. Merge the branches, run the full test suite, open a PR (needs your OK)
10. Deploy (needs your OK, a Railway account connected to GitHub, and an API token)

## Phase 2
Mock money movement on a double-entry, append-only ledger (rule 3 in decision 0001).
