> Superseded in part by decision 0003.

# 0002 — A demo neobank on Railway, as the first service

Date: 2026-12-08 · Status: accepted

## Context

Stage A runs from a notebook for 20 people. To show the product (to participants,
partners, a banking-partner conversation) we need something that looks and moves like
the bank account it will become, without touching anyone's real money or data.

## Decision

- **`services/demo` is the first service.** It is a small FastAPI app plus a CLI
  (`shortfall-demo`) on top of `shortfall_ml`, so the demo runs the same tested
  forecasting code as Stage A. It is packaged separately from `ml/` and shipped as the
  `runtime` stage of the repo's `Dockerfile`.
- **No real data, ever.** Customers, names, transactions and balances are generated.
  Every page shows a "Demo: fake customers, fake money" banner. Participant data stays
  under `data/` on one machine and is never loaded into the demo, its seed or Railway.
- **A demo clock instead of wall-clock time.** Seeding generates each customer's full
  history and future up front; the `demo_clock` row decides what is visible
  (`date <= today`). A daily cron (`shortfall-demo daily`) advances the clock one day
  and refreshes forecasts and alerts, so the demo shows shortfalls being predicted and
  then arriving. Because everything is generated, the demo can be wiped and reseeded at
  any time (`seed --reset`), and a fresh deploy seeds itself (`seed --if-empty`).
- **One shared password** (`DEMO_PASSWORD`) and a signed session cookie
  (`SESSION_SECRET`). There are no per-user accounts: nothing behind the login is real,
  and accounts would add auth code we would later have to replace anyway.
- **Postgres, not SQLite, on Railway.** Railway containers have ephemeral disks, so the
  web service and the cron service (separate containers) need a shared database that
  outlives deploys. Railway's Postgres provides it with a reference variable
  (`${{Postgres.DATABASE_URL}}`). SQLite stays the default for tests and quick local
  runs; CI also runs the demo tests and a seed/daily smoke against Postgres 18, the version Railway's Postgres uses.
- **Two Railway services from one repo and one image:** `web` and `daily-cron`, plus
  the database, all declared in `.railway/railway.ts` (Railway Infrastructure as Code).
- **Infrastructure as Code, not `railway.json`.** Railway deprecated config-as-code
  (`railway.json` / `railway.toml`); those files stop being read on 2027-01-01. Our
  services are new, so they start on IaC and never need a migration. Option names come
  from the `railway` npm package 3.20.3 types and are type-checked in CI. Secrets are
  `preserve()` in the file and set once in Railway, so they never enter git.

## Consequences and known risks

- Railway builds the Dockerfile's last stage; the IaC build config has no build-target
  field. `runtime` must therefore stay the final stage.
- The demo image carries the scientific Python stack (pandas, scipy via statsmodels,
  matplotlib), so it is large (about 760 MB unpacked, 170 MB compressed) even without dev tools.

## How this grows

`services/demo` is deliberately throwaway at the edges and reusable in the middle.
When Stage B starts, `services/api` becomes the real service: real auth per user,
linked accounts through an aggregator, audit logging, and no demo clock. What carries
over is the shape: a service package depending on `shortfall_ml`, a runtime image
target, Postgres, a scheduled job that refreshes forecasts, CI against a real database.
The demo keeps running separately, still on fake data, for showing the product. Real
data never flows into the demo, and demo data never flows into `services/api`.
