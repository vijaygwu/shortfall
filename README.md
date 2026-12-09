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
scripts/    repo tooling (the pre-commit data guard)
.github/    CI and CODEOWNERS
```

Later stages add `services/`, `app/` and `infra/` when they start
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

   The alert threshold defaults to 0.5 (see `shortfall_ml/run.py` for why).

## Data rules

1. Real participant data never enters git. `data/` is gitignored and the pre-commit
   guard blocks data files, account-like numbers and secrets.
2. Notebooks are committed without outputs (nbstripout).
3. Logic lives in `ml/src/`, not in notebooks, so the same tested code runs on
   synthetic and real data.
4. Synthetic data is regenerated from the seed in `ml/configs/synth.yaml`.
