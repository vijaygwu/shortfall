# 0003 — All users are synthetic

Date: 2026-12-08 · Status: accepted

## Decision

Every user in every stage is synthetic. There are no real participants, no recruiting,
no real bank exports, no real linked accounts and no real money. Vendors (aggregators,
payments, banking-as-a-service, KYC) are used only in sandbox mode or replaced by
simulators. This is permanent: there will never be real users. Shortfall is a fully
synthetic system, not a pilot ahead of a real launch.

## What changes

- **Gates become technical.** Each stage's kill/continue test is measured on synthetic
  data: forecast and shortfall metrics on held-out personas and scenarios, calibration,
  fairness ratios on synthetic proxy groups, reconciliation accuracy, fraud catch rate
  on injected attacks, reliability.
- **Demand is out of scope.** The memo's Stage A test ("at least 5 of 20 pay $5/month")
  cannot be run without real people, and neither can retention, real unit economics or
  real fraud. Each plan says so in one line under its limitations; none is a gate.
- **The synthetic generator becomes a product.** It is versioned, has realism checks, and
  grows harder scenarios (income shocks, lost gigs, seasonality, cold start, fraud and
  repayment behaviour) as the stages need them. Models trained on it learn its
  assumptions; every evaluation says so.
- **Compliance covers only a synthetic system:** clear demo labelling, never imitating
  a real bank or brand, no real personal data, vendor sandbox terms, and fair-lending
  and model-risk methods practised on synthetic data. Regulation for real customers is
  out of scope because there are none.

## What stays

- The real-data tooling already built (`ml/src/shortfall_ml/data/importers.py`, `run.py`)
  stays and is exercised with synthetic exports in every supported bank layout.
- The data rules stay: nothing real enters git, the pre-commit guard stays on.
- `docs/compliance/stage-a-consent-and-privacy.md` no longer applies, because there are
  no real participants. It is kept as a record of the original plan.
