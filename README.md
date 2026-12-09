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

## Data rules

1. Real participant data never enters git. `data/` is gitignored and the pre-commit
   guard blocks data files, account-like numbers and secrets.
2. Notebooks are committed without outputs (nbstripout).
3. Logic lives in `ml/src/`, not in notebooks, so the same tested code runs on
   synthetic and real data.
4. Synthetic data is regenerated from the seed in `ml/configs/synth.yaml`.
