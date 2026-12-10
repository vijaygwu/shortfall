# Plan: neutral layout labels in the importer (CO-A6, finding 2)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/layout-labels`

CO-A6, finding 2 (`cross-compliance.md`), decided 2026-12-10: export layouts use the
neutral labels `L1`–`L7` everywhere. The export writer (`data/exporters.py`) already did;
the importer, its tests and `test_run.py` still named real banks and a payment app as
format labels. This renames them. All data synthetic.

## What changed

1. **Importer** (`data/importers.py`). The docstring's layout list, the opening-balance
   list, two comments and one docstring use `L1`–`L7`. The `report["layout"]` value for a
   file with no header row is now `"headerless (L3)"`; nothing else reads that string
   (no caller in `ml/` or `services/`). Detection code is untouched: no column list, regex
   or branch changed.
2. **Importer tests** (`tests/test_importers.py`). The six fixture constants are named
   `L1`–`L6`, the parametrize ids are `L1`–`L6`, and two tests are renamed
   (`test_l5_skips_pending_rows`, `test_l6_description_combines_type_name_and_note`). The
   `L6` fixture's first transaction type, which carried the app's card product name, is
   now `Card Debit`; its expected description changes with it.
3. **End-to-end test** (`tests/test_run.py`). The helper is `_l1_export`, its file
   `l1.csv`, and the docstrings say layout `L1`.
4. **README.** Already used `L1`–`L7` only; no change.

## Mapping

Each importer format matched its exporter twin by column layout (the exporter's own
docstring lists `L1`–`L6` in the importer's order, and `test_exporters.py` round-trips
every layout through the importer). Every importer format has a twin; no new label was
needed.

| Label | Column layout | Order | Opening balance from |
|---|---|---|---|
| L1 | Details, Posting Date, Description, Amount, Type, Balance, Check or Slip # | newest first | running balance |
| L2 | summary lines, then Date, Description, Amount, Running Bal.; first row "Beginning balance as of ..." | oldest first | "Beginning balance" row |
| L3 | no header: date, amount, *, (blank), description | oldest first (either is read) | current balance |
| L4 | Account Number, Transaction Description, Transaction Date, Transaction Type, Transaction Amount (unsigned), Balance | newest first | running balance |
| L5 | Status, Date, Description, Debit, Credit (pending rows skipped) | newest first | current balance |
| L6 | payment-app layout: Date (with zone), Transaction Type, Amount, Net Amount, Notes, Name of sender/receiver | newest first | current balance |
| L7 | anything else: a date, a description, and a signed amount or debit/credit columns (the exporter writes Date, Description, Withdrawals, Deposits) | oldest first | current balance |

The `L6` test fixture carries more columns than the exporter writes (an id, currency,
fee, asset and status columns); the importer reads the same named columns from both.

## How it was judged

- The full test suite in Docker (`ml/tests` and `services/demo/tests`).
- Table A (`ml/scripts/acceptance_table.py --jobs 8`) before and after, diffed.
- A whole-word, case-insensitive search for every removed name in `ml/src`, `ml/tests`,
  `services/`, `README.md` and the configs.

## Results

- Tests in Docker: 270 passed (`ml/tests` and `services/demo/tests`).
- Table A: identical to the run on `ml/invented-names` (`diff` shows no difference;
  8 seeds x 500 accounts, 54,752 forecasts per method).
- Name search: 0 whole-word matches for the removed names in `ml/src`, `ml/tests`,
  `services/`, `README.md`, the Docker and package configs, `scripts/`, or anywhere in
  the repository outside `docs/plans/` and `docs/memos/`.

Historic plan docs in `docs/plans/` keep their history and are not swept.
