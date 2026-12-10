# Plan: the stale-wording sweep (Stage A step 12)

Date: 2026-12-10 · Status: done, pending review · Branch: `docs/stale-wording`

Stage A's step 12 (stage-a-concierge-forecasts.md, section 10 and section 8; decision 11):
the six places in cross-compliance.md's CO-A3 table, fixed as that table says, so the repo
reads as decision 0003 does: all users are synthetic, for good. Docs, comments and
docstrings only; no behaviour changes. The branch starts from `ml/short-history` (steps 4
and 7).

## The six places, before and after

1. **Root `README.md`.**
   - *Stage table:* before, Stage A served "20 people" and Stage B's gate was "≥ 5 of 20 pay
     $5/month", Stage C's a lawyer's sign-off. After, every stage is synthetic and each gate
     is the one in `docs/plans/README.md`'s index (A's synthetic gates, 1,000+ synthetic
     user-months, simulated advance economics). An opening paragraph states decision 0003
     and points to the Stage A plan.
   - *"Forecast a real participant" becomes "Run the synthetic pilot":* before, it told the
     reader to export 90 days from their bank's website and import it. After, it points to
     the pilot replay (`python -m shortfall_ml.eval.pilot`, step 10's, marked as such) and
     shows the same path by hand for one account: generate, write an `L1` export with the
     export writer (which copies the manifest), import, run. The four commands were run as
     written, on scratch paths, on this branch. The list of bank layouts is gone from this
     section; it names `L1`–`L7`.
   - *Data rule 1:* before, "Real participant data never enters git". After, CO-A4's
     wording, followed by the existing sentence on `data/` and the pre-commit guard. Rule 3
     no longer says "synthetic and real data"; the demo section no longer says "participant
     data stays under `data/`".
2. **The consent note:** a first line, CO-A3's exact words: "No longer applies (decision
   0003). Kept as a record." Nothing else changes.
3. **Decision 0002:** one line at the top, "Superseded in part by decision 0003." The record
   itself is not rewritten.
4. **The memo** (`docs/memos/ai-first-neobank.md`): one line at the top pointing to decision
   0003. The demand test and real-customer stages no longer apply, and the memo stays the
   source for product and ML design.
5. **`docker-compose.yml`, `.dockerignore`, `.gitignore`:** comments only. Before, they spoke
   of "participant data" and "real participant data". After, they say all data is generated
   (decision 0003). The compose header's `run.py --participant p01 --save` example now reads
   `s01` and says it needs a generated export imported first (the README section).
6. **Docstrings.**
   - `run.py`: "Forecast one participant from their imported history" becomes "Forecast one
     imported synthetic account". A paragraph says "participant" in the flag, folder and
     function names is the first plan's word and is renamed only when Stage B reuses the code.
   - `data/importers.py`: "a real export is the final test" becomes "the export writer writes
     generated data in each of these layouts, as `L1`–`L7`; no real export is ever imported".
     "Given by the person" becomes "given on the command line". It gets the same paragraph
     on naming. Step 4's dataset-id paragraph is kept.
   - `data/schema.py`: "synthetic data and real participant exports" and "one person's
     account" now describe the generator's tables, the exports made from them and one
     synthetic account.
   - `tests/test_importers.py`: its module docstring says "each supported layout (synthetic
     only)" instead of "each bank's layout".

A check confirms that the four Python files differ from `HEAD` in docstrings only: their
syntax trees, docstrings removed, are equal.

## Left as they are, and why

- **Names in code:** the `--participant` flag, `data/participants`, `forecast_participant`,
  `write_participant`, the `participant_id` record field, the `argparse` help strings
  ("Import a bank CSV export for one participant") and the "Participant …" header line
  `run.py` prints. These are code and output, not docstrings. CO-A3 moves the renames to
  the Stage B plan's realism step (its step 15).
- **Bank layout names** in the importer's docstring, its code and tests (the `CHASE`, `BOFA`
  … fixtures and `test_run.py`'s "Chase's layout"): Stage A decision 11 and CO-A6 decision
  2 keep them as format labels until after the review.
- **Real company names** in example descriptions (`schema.py`'s and `test_importers.py`'s
  streaming-service example) and the memo's title: CO-A6 decision 1 is still open for
  everything but the lender names.
- **The body of the memo, decision 0002 and the consent note:** records are not rewritten
  (CO-A3).
- **`docs/plans/`:** not one of the six places. Older plans describe the first plan as
  history.
