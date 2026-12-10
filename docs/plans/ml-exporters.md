# Plan: export writers (Stage A step 2)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/exporters`

Stage A's step 2 (stage-a-concierge-forecasts.md, section 10; ML-S2; T5a's line). All
data synthetic.

## Changes

`ml/src/shortfall_ml/data/exporters.py`: `write_export(txns, opening_balance, layout,
out_dir, start, end, name)` writes one account's history as a bank-style CSV export, and
`write_all` writes it in every layout.

- **Seven layouts, `L1`–`L7`.** `L1`–`L6` are the layouts in the order the importer's
  docstring lists them; `L7` is its "anything else": Date, Description, Withdrawals,
  Deposits. `L6` is the payment-app layout, which step 6 deals with. Each is defined by
  its column list alone.
- **No names.** File names are `<participant or account id>_<layout>_<start>_<end>.csv`.
  No header, file name, test or record names a bank. The one account-number column
  (`L4`) is written empty.
- **Full and partial files.** A partial file covers `start` to `end`, as a weekly export
  would. Its balances are the true ones: the opening balance plus everything before
  `start`. The result carries `current_balance`, the balance after `end`, which the
  importer needs for the four layouts with no balance on file (`L3`, `L5`, `L6`, `L7`).
- Each layout exercises a different part of the importer: newest-first order (`L1`,
  `L4`, `L5`, `L6`), a "Beginning balance" row after summary lines (`L2`), no header
  (`L3`), unsigned amounts with a debit or credit type (`L4`), debit and credit columns
  (`L5`, `L7`), amounts with commas and a dollar sign (`L2`, `L5`, `L6`), and timestamps
  with a zone (`L6`).

The importer is unchanged.

## Tests

`ml/tests/test_exporters.py`, 4 tests:

- **Full files:** 60 synthetic accounts (some opening late) × 7 layouts = 420 files.
  Each one read back gives the same dates, signed amounts and descriptions, the same
  opening balance and the same daily balances, to the cent. In `L6` the importer
  rebuilds the description from the type and notes columns, so the test checks that it
  contains the original; step 6 makes the message match.
- **Partial files:** 12 accounts with at least 90 days of history, 7 layouts, a window
  from day 40 to 10 days before the end. Same checks, against the true balance at the
  window's start.
- **Headers and names:** each layout's header is exactly its column list; file names
  carry only the participant id, the layout id and the dates; `L4`'s account-number
  column is empty.
- **Refusals:** an unknown layout, an empty window, and more than one account.

154 ML tests pass in the repo's `test` container (`docker compose run --rm test`), and
locally.
