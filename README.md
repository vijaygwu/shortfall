# shortfall

An AI that predicts and prevents cash shortfalls for people with irregular income
(gig, hourly, freelance). It starts as forecasts on top of people's existing bank
accounts and grows, stage by stage, into a bank account with fair shortfall cover.

**Current stage: A — concierge forecasts.** See the decision memo in
[`docs/memos/ai-first-neobank.md`](docs/memos/ai-first-neobank.md).

| Stage | What | Gate to start |
|---|---|---|
| A | Weekly shortfall forecasts for 20 people, from a notebook | — (now) |
| B | Forecast app on linked accounts | ≥ 5 of 20 pay $5/month and ≥ 60% of shortfalls caught, by 2026-12-22 |
| C | Micro-advances with explainable underwriting | Fintech lawyer sign-off and 1,000+ user-months of data |
| Bank | Account, debit card, shortfall cover via a banking partner | Stage C repayment and unit economics hold |

## Layout

```
docs/       memos, decision records, compliance notes
ml/         Python ML package (src/shortfall_ml), notebooks, configs, tests
data/       local only, never committed (synthetic/ and participants/)
services/   demo/: the demo neobank (fake customers, fake money), see "Demo on Railway"
infra/      railway/: per-service Railway config for the demo
scripts/    repo tooling (the pre-commit data guard)
.github/    CI and CODEOWNERS
```

Later stages add more of `services/`, `app/` and `infra/` when they start
(see [`docs/decisions/0001-repository-layout.md`](docs/decisions/0001-repository-layout.md)).

## Setup

```bash
python3.12 -m venv ml/.venv    # needs Python 3.12+ (brew install python@3.12)
ml/.venv/bin/pip install -e "ml[dev]"
ml/.venv/bin/pre-commit install
```

## Run Stage A on synthetic data

```bash
ml/.venv/bin/python -m shortfall_ml.data.synth --config ml/configs/synth.yaml   # writes data/synthetic/
ml/.venv/bin/pytest ml/tests
ml/.venv/bin/jupyter nbconvert --to notebook --execute ml/notebooks/01_stage_a_forecast.ipynb --output-dir ml/notebooks/output
```

## Forecast a real participant

1. Export 90 days of checking-account transactions as CSV from the bank's website.
   Save it under `data/participants/` (never committed). Remove account numbers if the
   bank includes them; the importer also drops account-number columns.
2. Import it under a short id, never a name:

   ```bash
   ml/.venv/bin/python -m shortfall_ml.data.importers data/participants/export.csv --participant p01
   # no running-balance column in the export? add your balance today:
   #   --current-balance 523.10
   ```

   Understood layouts: Chase, Bank of America, Wells Fargo, Capital One, Citi, Cash App,
   and any export with a date, a description and an amount (or debit/credit) column.
   Check the printed summary: dates covered, money in/out and the ending balance should
   match the bank's website. Use `--flip-sign` if deposits come out negative.
3. Forecast and print the weekly message:

   ```bash
   ml/.venv/bin/python -m shortfall_ml.run --participant p01 --save
   ```

   The alert threshold defaults to 0.10 (see `shortfall_ml/risk/shortfall.py` and `docs/plans/ml-forecast-followup.md`).

## Run in Docker

```bash
docker compose build
docker compose run --rm test        # ML unit tests (dev image)
docker compose up jupyter           # http://127.0.0.1:8888
```

The `Dockerfile` has two targets: `dev` (dev extras, pytest, Jupyter; used by the
`app`, `test` and `jupyter` services) and `runtime` (the last stage: runtime
dependencies only, runs the demo web app; this is what Railway builds).

## Demo on Railway

`services/demo` is a **demo neobank**: made-up customers with made-up transactions,
running the real Stage A forecasts and showing the weekly shortfall messages a
customer would get. It exists to show the product, not to run it.

**Fake data only.** Every page carries a "Demo: fake customers, fake money" banner.
No real participant data, real names, real account numbers or real money ever go
into the demo database, its seed, its logs or Railway. Participant data stays under
`data/` on this machine (see Data rules). The demo is behind one shared password
(`DEMO_PASSWORD`); it is not a security boundary for anything real, because there is
nothing real behind it.

The demo has its own clock. Seeding generates all transactions up front, past and
future; a transaction is visible once its date is on or before the demo clock's
"today". A daily job advances the clock one day and refreshes forecasts, so the demo
moves forward on its own and can be wiped and reseeded at any time.

### Run it locally

```bash
docker compose up demo-web          # Postgres, then seed, then http://127.0.0.1:8000
                                    # password: $DEMO_PASSWORD, default "demo"
docker compose run --rm demo-seed shortfall-demo daily          # advance one day
docker compose run --rm demo-seed shortfall-demo seed --reset   # wipe and reseed
docker compose down -v              # stop and delete the local demo database
```

Compose binds every port to 127.0.0.1 only. Its database password is a local
development default; Railway never reads it.

### Deploy

Railway is configured as code in [`.railway/railway.ts`](.railway/railway.ts)
(Railway Infrastructure as Code): one Postgres database and two services built from
the repo's `Dockerfile` (Railway builds its last stage, `runtime`).

| Resource | What it does |
|---|---|
| `postgres` | the demo database; services get `DATABASE_URL` from it by reference |
| `web` | `shortfall-demo web` on `$PORT`; before each deploy, `shortfall-demo seed --if-empty`; health check `/healthz`; restarts on failure up to 5 times |
| `daily-cron` | `shortfall-demo daily` at 06:00 UTC: moves the demo date forward one day and refreshes forecasts; never restarts |

You need a Railway account connected to GitHub and the Railway CLI. Nothing deploys
automatically until you turn it on (step 5).

1. Log in and create or link the project: `railway login`, then `railway link`.
2. Preview: `railway config plan`. Check it creates exactly `postgres`, `web` and
   `daily-cron` and deletes nothing.
3. Apply: `railway config apply`.
4. Set the two secrets once, in the dashboard or with the CLI, on **both** services.
   The config file only says "keep what Railway holds" (`preserve()`), so they never
   appear in git:

   | Variable | Value |
   |---|---|
   | `DEMO_PASSWORD` | a password you share with demo viewers |
   | `SESSION_SECRET` | random: `python -c "import secrets;print(secrets.token_urlsafe(32))"` |

   On Railway the app refuses to start if either is missing or still a local default
   (`demo`, `dev-only-not-secret`). Then deploy `web`, give it a public domain
   (Settings, Networking), and trigger `daily-cron` once by hand to check it.
5. Optional, plan on PR and apply on merge: add a Railway project token as the
   repository secret `RAILWAY_TOKEN` and set the repository variable
   `RAILWAY_IAC_ENABLED` to `true`. The `Railway config` workflow then posts a plan on
   pull requests that touch `.railway/` and applies the reviewed plan when they merge.

To type-check the config after editing it: `npm install && npm run typecheck`
(Node is only for this; the app is Python).

Two things to know once it is live:

- **Login lockout is shared.** After 5 wrong passwords in 5 minutes, logins from that
  address are refused for 5 minutes. Behind Railway's proxy every visitor can look like
  the same address, so one person's typos can lock everyone out briefly. Acceptable for
  a demo password; the app deliberately does not trust `X-Forwarded-For`.
- **Secure cookies** turn on automatically on Railway (`RAILWAY_ENVIRONMENT` is set).
  Set `SESSION_HTTPS_ONLY=1` to force them anywhere else, or `0` to turn them off.

## Data rules

1. Real participant data never enters git. `data/` is gitignored and the pre-commit
   guard blocks data files, account-like numbers and secrets.
2. Notebooks are committed without outputs (nbstripout).
3. Logic lives in `ml/src/`, not in notebooks, so the same tested code runs on
   synthetic and real data.
4. Synthetic data is regenerated from the seed in `ml/configs/synth.yaml`.
