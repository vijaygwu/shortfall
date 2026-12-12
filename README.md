# shortfall

An AI that predicts and prevents cash shortfalls for people with irregular income
(gig, hourly, freelance). It starts as forecasts on existing bank accounts and grows,
stage by stage, into a bank account with fair shortfall cover.

**All users are synthetic, for good** ([decision 0003](docs/decisions/0003-synthetic-users-only.md)).
There are no real participants, no recruiting, no payments and no real bank exports, and
there never will be. Every gate is measured on generated data.

**Current stage: A — a synthetic pilot of weekly forecasts.** See the plan in
[`docs/plans/stage-a-concierge-forecasts.md`](docs/plans/stage-a-concierge-forecasts.md),
the plans index in [`docs/plans/README.md`](docs/plans/README.md), and the decision memo in
[`docs/memos/ai-first-neobank.md`](docs/memos/ai-first-neobank.md) (the source for product
and ML design; its demand test no longer applies).

| Stage | What | Gate to start |
|---|---|---|
| A | Synthetic pilot: weekly shortfall forecasts on held-out synthetic personas | — (now) |
| B | Forecast app on synthetic linked accounts | A's synthetic gates: at least 60% of shortfalls caught 7 days ahead, at most 1 false alarm per user per month |
| C | Simulated micro-advances with explainable underwriting | B's synthetic gates and 1,000+ synthetic user-months |
| D | Account and debit card, mock-first (vendor sandboxes at most) | C: simulated advance economics work |

## Layout

```
docs/       memos, decision records, compliance notes
ml/         Python ML package (src/shortfall_ml), notebooks, configs, tests
data/       local only, never committed (synthetic/, exports/, participants/: all generated)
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
ml/.venv/bin/pip install --require-hashes -r requirements/dev.lock   # pinned, as in CI and Docker
ml/.venv/bin/pip install --no-deps --no-build-isolation -e ml -e services/demo
ml/.venv/bin/pre-commit install
```

Every Python dependency is pinned with hashes in `requirements/dev.lock` (and its runtime
subset, `requirements/runtime.lock`, for the image Railway builds). After editing a
`pyproject.toml`, run `scripts/lock.sh` and commit the locks; `ml/tests/test_lock.py`
fails until they agree (FR-A3, `docs/plans/infra-lock-file.md`).

## Run Stage A on synthetic data

```bash
ml/.venv/bin/python -m shortfall_ml.data.synth --config ml/configs/synth.yaml   # writes data/synthetic/
ml/.venv/bin/pytest ml/tests
ml/.venv/bin/jupyter nbconvert --to notebook --execute ml/notebooks/01_stage_a_forecast.ipynb --output-dir ml/notebooks/output
```

## Run the synthetic pilot

The pilot replay (`shortfall_ml/eval/pilot.py`, added by Stage A's step 10) draws a panel
of synthetic accounts and, date by date, writes each one's export, imports it and
forecasts it, then scores the saved forecasts:

```bash
ml/.venv/bin/python -m shortfall_ml.eval.pilot --help   # options: --config --seed --n-accounts --out --jobs
```

The same path by hand, for one synthetic account. Every step uses generated data only: the
importer and `run.py` stop on data with no dataset id (Stage A, step 4).

1. Generate a dataset. This writes `data/synthetic/`, with a `manifest.json` holding its
   dataset id:

   ```bash
   ml/.venv/bin/python -m shortfall_ml.data.synth --config ml/configs/synth.yaml
   ```

2. Write one account's history as a CSV export with the export writer
   (`shortfall_ml/data/exporters.py`, layouts `L1`–`L7`). It copies the manifest beside
   the export:

   ```bash
   ml/.venv/bin/python -c "
   import pandas as pd
   from shortfall_ml.data.exporters import write_export
   t = pd.read_csv('data/synthetic/transactions.csv'); a = pd.read_csv('data/synthetic/accounts.csv')
   acct = a['account_id'].iloc[0]
   print(write_export(t[t['account_id'] == acct], a['opening_balance'].iloc[0], 'L1',
                      'data/exports', manifest='data/synthetic/manifest.json').path)"
   ```

3. Import it under a short id. The importer reads the manifest beside the export and
   copies the dataset id into `data/participants/s01/` (the folder and flag keep the
   first plan's name, "participant"; each one is a synthetic account):

   ```bash
   ml/.venv/bin/python -m shortfall_ml.data.importers data/exports/acct_0001_L1_*.csv --participant s01
   # a layout with no balance column (L3, L5, L6, L7)? give the balance after the export:
   #   --current-balance 523.10
   ```

   Check the printed summary: dates covered, money in and out, the ending balance and
   the dataset id.
4. Forecast and print the weekly message. Its first line names the dataset:

   ```bash
   ml/.venv/bin/python -m shortfall_ml.run --participant s01 --save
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
No real person's data, real names, real account numbers or real money ever go
into the demo database, its seed, its logs or Railway. Generated Stage A data stays
under `data/` on this machine (see Data rules). The demo is behind one shared password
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
the repo's `Dockerfile` (Railway builds its last stage, `runtime`). Both services deploy
from the branch `demo-live`, not `main`, so a merge never redeploys the demo; the branch
is moved forward only when a deploy is approved (`git push origin <commit>:demo-live`).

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

To type-check the config after editing it: `npm ci --ignore-scripts && npm run typecheck`
(Node is only for this; the app is Python). `npm ci` installs exactly `package-lock.json`;
to change a version, edit `package.json` and run
`npm install --package-lock-only --ignore-scripts` (docs/plans/infra-pin-rest.md).

Two things to know once it is live:

- **Login lockout is shared.** After 5 wrong passwords in 5 minutes, logins from that
  address are refused for 5 minutes. Behind Railway's proxy every visitor can look like
  the same address, so one person's typos can lock everyone out briefly. Acceptable for
  a demo password; the app deliberately does not trust `X-Forwarded-For`.
- **Secure cookies** turn on automatically on Railway (`RAILWAY_ENVIRONMENT` is set).
  Set `SESSION_HTTPS_ONLY=1` to force them anywhere else, or `0` to turn them off.

## Data rules

1. No real person's data, ever: no real bank export, yours included; no real name with
   real details; no real account or card number. Everything is generated. `data/` is
   gitignored and the pre-commit guard blocks data files, account-like numbers and
   secrets.
2. Notebooks are committed without outputs (nbstripout).
3. Logic lives in `ml/src/`, not in notebooks, so the notebooks, the pilot and the demo
   run the same tested code.
4. Synthetic data is regenerated from the seed in `ml/configs/synth.yaml`.
