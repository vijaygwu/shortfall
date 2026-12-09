# 0001 — One repository for the whole product, grown stage by stage

Date: 2026-12-08 · Status: accepted

## Decision

- One repository (`shortfall/`) holds the ML package, later services, the app,
  infrastructure and the compliance docs.
- Folders are added only when their stage starts. Stage A has `docs/`, `ml/`,
  `scripts/`, `.github/`; `data/` exists locally and is never committed.
- Target layout at the bank stage:

  ```
  app/        mobile app
  services/   api, pipeline, ledger, onboarding, payments, cards, audit
  ml/         forecasting -> underwriting -> fraud models, with model cards
  infra/      environments, deployment, secrets
  docs/       memos, decisions, compliance (privacy, fair lending, model risk)
  .github/    CI, CODEOWNERS, required reviews
  ```

## Rules

1. **Raw card numbers never enter this repository or our systems.** Use the card
   processor's tokens, which keeps the codebase out of PCI DSS scope.
2. **Real customer data never enters git.** Enforced by `.gitignore` and the
   pre-commit guard in `scripts/check_no_data.py`.
3. **The ledger is the source of truth** once money moves: double-entry, append-only,
   corrections by reversal.
4. **Credit models ship with a model card** (data, features, validation, fairness
   checks) under `ml/model_cards/`.
5. **Ledger, payments and compliance paths require an owner's review** (`.github/CODEOWNERS`).

## When to revisit

If a compliance audit or a much larger team calls for it, split `services/ledger/` and
`services/payments/` into their own tightly controlled repository. Not expected for 12+ months.
