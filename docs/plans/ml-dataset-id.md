# Plan: dataset ids and the 1.2.0 rename (Stage A step 1b)

Date: 2026-12-09 · Status: done, pending review · Branch: `ml/dataset-id`

Stage A's step 1b, with the founder's decisions of 2026-12-09: generator 1.2.0
(cross-ml-platform.md, decision 3) and the five brand strings renamed with the two lender
names (cross-compliance.md, decision 1, in part). All data synthetic.

## Changes

1. **Version and dataset id** (ML-S13, ML-A1). `data/synth.py` has
   `GENERATOR_VERSION = "1.2.0"`, `config_hash(cfg)` (8 hex characters over every config
   field, seed included) and `dataset_id(cfg)` = `gen1.2.0-<hash>-s<seed>`.
2. **Manifest.** `write(tables, out, cfg)` also writes `manifest.json`: id, version,
   commit, config hash, seed, the full config and row counts. The config in it rebuilds the
   dataset. The command line passes the config and prints the id. It stays out of git with
   the data.
3. **Guard.** `ml/tests/test_dataset_id.py` generates 30 accounts of the standard and the
   hard config and compares a checksum of every table with
   `ml/tests/data_checksums.json` for the current version. Changed data under the same
   version fails CI; the failure says to bump the version and add the new checksums.
4. **Renames.** Invented names, same structure, same random draws:

   | Was | Now |
   |---|---|
   | Two bank lenders on the car-loan bill | `BRIGHTLANE AUTO`, `SUMMITVALE AUTO` |
   | A payment processor's payout | `QUILLPAY TRANSFER ST-…` |
   | A card reader's merchant line | `CORNER TACO TRUCK` |
   | An app store's bill (and its stream key) | `NIMBUSVAULT STORAGE BILL` (`cloud-storage`) |
   | An auto lender's payment (`new_bill` scenario) | `TALLGRASS AUTO FIN PMT` |
   | A hospital's payment plan (`new_bill` scenario) | `KESTREL HEALTH PAYMENT PLAN` |

   The wider sweep of other brands waits on the rest of cross-compliance.md's decision 1.
   The cleaner's own examples and tests keep their real-format strings: they test parsing,
   and no screen shows them.

## How it was judged

Step 1a's Table A script does not exist yet, so a stronger check stood in: the full
backtest (fix 1 defaults, 500 paths, the shared reference population, threshold 0.10) on
the standard set and the 8 hard development sets, before and after.

## Results

- **Data:** every transaction id, account, date and amount identical on all 9 sets, and the
  scenario labels too. 11,700 to 14,500 descriptions per set renamed. Old and new merchant
  keys map one to one.
- **Table A unchanged.** Every group's shortfalls and catches are equal: hard total
  3,358 of 3,970 (84.6%), 0.38 false alarms, coverage 0.729; standard 92.3%, 0.37, 0.819;
  `cold_start` 78 of 189, `shock_cluster` 166 of 400, control 516 of 544. One coverage
  moves in the third digit (seasonal 0.660 to 0.661). So 1.2.0, a minor bump, holds.
- **Not bit-identical.** 0.5–0.8% of forecast rows move, by at most 0.03 in the 7-day
  chance; 2 of 62,752 forecasts change whether they warn, and no count of shortfalls
  caught changes. Cause: detected streams are sorted by merchant name
  (`recurring/detect.py`), so new names reorder the random draws, the way a different seed
  would. Stage A's step 5 (each account's own random stream) removes this dependence.
- Tests: 6 new; 188 pass.
