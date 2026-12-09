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
  runs; CI also runs the demo tests and a seed/daily smoke against `postgres:16`.
- **Two Railway services from one repo and one image:** `web` and `daily-cron`, each
  with its own config file under `infra/railway/`, because a repo root can hold only one
  default `railway.json`.

## Consequences and known risks

- **Railway config-as-code is deprecated.** Railway now prefers Infrastructure as Code
  (`.railway/railway.ts`, applied with `railway config plan/apply` or its GitHub
  Action) and says existing `railway.json`/`railway.toml` files stop being read on
  2027-01-01. `infra/railway/*.json` works until then. Before that date, migrate with
  `railway config migrate` (follow Railway's migration order: generate, clear the
  Config File path, delete the old file, then plan and apply) or set the same values in
  the service settings by hand.
- Railway builds the Dockerfile's last stage; config-as-code has no build-target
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
