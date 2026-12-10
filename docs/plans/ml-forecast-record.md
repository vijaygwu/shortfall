# Plan: forecast record and dataset id (Stage A step 4)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/forecast-record`

Stage A's step 4 (stage-a-concierge-forecasts.md, section 10; section 6's "Forecast
record", "Manifest" and "The id travels with the data"; decision 12, decided: stop on
data with no dataset id; CO-A1, CO-A2, CO-A4, FR-A7). All data synthetic.

## Changes

1. **`run.py --save` writes the forecast record.** Beside `forecasts/<date>.txt` it writes
   `forecasts/<date>.json`. `<date>` is the forecast date, also when `--as-of` is not
   given, so `latest.txt` is gone. A saved file is never overwritten: if either file for
   that date exists, nothing is written and `run.py` stops with "a saved forecast is
   never overwritten". Both files are opened in exclusive-create mode.
2. **What the record holds** (`run.forecast_record`):
   - `participant_id`, `forecast_date`, `history_days`, `balance_today`;
   - `days`: 14 entries of `date`, `p10`, `p50`, `p90`, to the cent;
   - `chance_short_7`, `chance_short_14`;
   - `rule`: `{"threshold": 0.1, "on": "chance_short_7"}` and `warned` (decision 3b);
   - `bills_quoted` and `pay_quoted`: merchant, signed amount and date of each bill and
     of the next pay the message quotes, chosen as `weekly_message` chooses them;
   - `n_paths`, `commit` (the checked-out commit, or "unknown");
   - `dataset_id` (the participant's set) and `reference_id` (the reference population).
3. **The text starts with a line naming the dataset.** `run.py` prints, and saves, first:
   `Dataset gen1.2.0-xxxxxxxx-sN: synthetic data, not a real person's account.` The line
   is added in `main`, not in `render`, so `render` keeps its shape (step 7 changes it).
4. **The id travels with the data.**
   - Export writer: `write_export` and `write_all` take an optional `manifest` (the dict
     from `synth.manifest`, or the path of a `manifest.json`), and `copy_manifest` puts
     it beside the files as `manifest.json`. Without it they write only the CSV, as before.
     A folder holds one dataset: a manifest with another id there is an error.
   - Importer: `export_dataset_id` reads the id from the `manifest.json` beside each
     export. `write_participant(result, out_dir, dataset_id)` now takes the id and writes
     it to the participant folder as `dataset.json`. A folder that already holds another
     dataset's id is refused. The summary prints `dataset: <id>`.
   - `run.forecast_participant` reads `dataset.json` first (`participant_dataset_id`).
5. **Both stop when the id is missing** (decision 12). The importer stops, writing
   nothing, on an export with no manifest beside it or one without a valid id
   (`gen<version>-<8 hex>-s<seed>`). `run.py` stops on a participant folder with no
   valid `dataset.json`. Both errors start "no dataset id" and say what to do.
   `MissingDatasetId` is a `BankImportError`, so a `ValueError`.
6. `data/synth.py`: `_commit` is renamed `code_commit`, so `run.py` can record it. No data
   changes, so the generator version stays 1.2.0.

## Tests

- New, `test_forecast_record.py`, one synthetic account through `L1` with its manifest:
  - the id goes manifest -> `dataset.json` -> the record, beside the reference id;
  - the record's keys and values equal the forecast made again: 14 days of P10/P50/P90,
    both chances, the rule, `warned` (equal to the 7-day rule and to "Heads up" in the
    message), the paths;
  - every bill and the pay in the record are quoted in the saved message;
  - the saved text and the printout start with the dataset line;
  - a second save on the date stops and leaves both files unchanged, and the `.json`
    alone still blocks it;
  - the importer stops on an export with no manifest, and on a manifest with an empty
    id, and writes nothing; `run.py` stops on a folder with no `dataset.json`;
  - one folder holds one dataset, for exports and for participants; `write_export`
    without a manifest writes only the CSV.
- Updated to carry an id, none weakened: `test_run.py` (the export gets a manifest; the
  saved files are `<date>.txt` and `<date>.json`, and `latest.txt` is checked absent),
  `test_payment_layout.py`, `test_importers.py` (the participant-name test now has a
  manifest, so only the name can stop it, and checks the message), `test_reference.py`
  and `test_one_pool.py` (their hand-built folders get `dataset.json`).
- 229 pass locally (ML and demo); the ML tests' 178 pass in the repo's `test` container.

## Table A

Unchanged: `ml/scripts/acceptance_table.py --jobs 8` writes the same file as after step 3,
byte for byte. This step touches no forecast number.

## Left out

- The README's "Forecast a real participant" section now fails at the import step, as
  decision 12 intends. Step 12 (the stale-wording sweep) removes it.
- The quoted bills and pay are picked in `run.py` with the same rule and defaults as
  `weekly_message`, rather than shared with it, to keep this change out of
  `messages/weekly.py` while step 7 edits it. A test ties the two together. They can
  share one helper once both steps merge.
- Merchant names in the record come from the generator, as in the message.
