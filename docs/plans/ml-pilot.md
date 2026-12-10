# Plan: the pilot replay (Stage A step 10)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/pilot`, based on `ml/short-history`

Stage A's step 10 (stage-a-concierge-forecasts.md, section 10; T5a–T5e in section 2; the
pilot and the reading pack in section 4; the pilot panel in section 6). All data synthetic.

## Changes

1. **`ml/src/shortfall_ml/eval/pilot.py`, new.**
   `python -m shortfall_ml.eval.pilot --config ml/configs/synth_hard.yaml --seed N --n-accounts N --out DIR [--jobs N] [--panel N] [--dates N]`.
   - **The panel.** 490 participants by default, drawn from the generated set with a
     generator seeded by the set's seed: 70 per income type, without replacement. The
     k-th participant drawn of the i-th income type gets layout `L[(i + k) mod 7]`, so
     there are 70 per layout and 10 per income type and layout. If a type has too few
     accounts, the replay stops and names the type and its count. `--panel` must be a
     multiple of the number of income types; `--panel 7` gives one per type and one per
     layout.
   - **Ids.** Each participant keeps its generated account id (`acct_0457`), as the
     plan's section 4 says, and never a name. A `p001` id would break T5d by design:
     each account's random draws are keyed by its id (`simulate.account_rngs`).
   - **The replay.** It runs date by date over the batch report's forecast dates
     (`backtest.origins`: 16 dates, 2026-07-30 to 2026-11-12). For each participant it
     follows the week in section 4. The export is written in its layout with the
     manifest beside it. The first file runs to the day after the forecast date. Later
     files overlap the last one by 7 days, and every second file is cut halfway through
     its last day. The importer's own `main()` imports the file, with
     `--current-balance` for the four layouts that need it. Then `run.py`'s own `main()`
     runs with `--as-of <date> --save`. Both run in-process, with their printout
     captured. A late opener joins on the first forecast date on or after its first
     transaction, as the batch does.
   - **`--jobs`.** The reference pool and calibration are worked out once per date in
     parallel and preloaded into every worker, as `eval.scenarios` does. The panel is
     split round-robin into shares, and each worker replays its share date by date. The
     saved files do not depend on `--jobs`: a test checks this, and two runs at real
     size gave identical records.
   - **Scoring** reads only the saved `.json` and `.txt` files. It compares them with
     the generator's truth, kept under `truth/` and never in a participant folder
     (ML-S14).
   - **The batch side** is `run_backtest(reference="shared")` on the panel's accounts of
     the same set, split by date across workers. With the shared pool, an account's row
     depends only on its own data, so these are the same rows the whole set's report
     gives. `test_gate_report.py` already checks that chunks do not change rows.
   - **Outputs** go to `<out>/<dataset id>/`: `exports/`, `participants/`, `truth/`
     (the panel, balances, scenario labels, and the generator's own rows for the layout
     check), `roundtrip/`, `pack/reading_pack.md`, `manifest.json`, `t5.md` and
     `t5.json`. The replay refuses a folder that is not empty, because a saved forecast
     is never overwritten.
2. **`eval/backtest.py`:** `run_backtest(results=[...])` collects each date's
   simulation forecast, so the batch's P10, P50 and P90 can be compared with the
   records. It changes no number.

## The checks

| Test | What the replay checks |
|---|---|
| T5a | Each participant's full history is written in all 7 layouts and imported with the importer's `main()`. Dates and signed amounts must equal the generator's in order, and daily balances over the set's 180 days must match to the cent |
| T5b | After every weekly import, the balance rebuilt from the stored folder on the forecast date equals the generator's to the cent |
| T5c | Every participant-week has a saved `.txt` with a message and a `.json` record |
| T5d | Each record matches the batch row for its account and date: the same warn decision, 7- and 14-day chances exactly, and all 14 days of P10, P50 and P90 within 1 cent. Every saved message equals the message `run.py` makes from the generator's own rows on that date. The 7 full-history imports of T5a give one message on the participant's last forecast date |
| T5e | Every line of the message must be one the template makes. Each figure in it is checked against the record: dates, dollar amounts, chances, history days, bills, pay and the warning's sizes and days. So are the header and the 14-day table that `run.py` prints above it. "Heads up" must appear exactly when `warned`, and `warned` must equal "7-day chance >= threshold". No "on track" may appear under 60 days. The `.txt`'s first line, and the `.json`'s `dataset_id` and `reference_id`, must name the dataset and the reference population |

Two limits of T5e:

- **Rounding.** A dollar figure that `run.py` prints from an unrounded number may differ
  by $1 from the cent-rounded record when the value is within a cent of half a dollar.
  The check accepts either neighbour there. Low points and the warning's sizes come from
  values already rounded to the cent, so they must match exactly. (Amended in step 11, `ml-gate.md`: they are rounded twice, by numpy
  and by Python, and the seed-11 rehearsal found one a cent apart; the check now accepts
  one cent either way.) Two days can tie for
  the low point at the cent; then either day is accepted.
- **The "until" day.** (Closed by `ml-until-dates.md`.) The "until <day>" in a warning is
  the first pay after the short day. When this step was written, the record kept only
  the first pay. When that pay fell before the short day, the record could not pin the
  date down, and the check only confirmed that it came after the short day. This
  happened for 569 dates at real size. The record now keeps every expected pay in the
  35-day pay window (`pay_expected`). Each "until" date is checked exactly against it,
  and so is a warning with no "until". At real size on seed 1207, 1,499 dates were
  checked exactly and 0 were wrong.

## Measured at real size

The command, from the repo root on this laptop (18 cores, 48 GB):
`python -m shortfall_ml.eval.pilot --config ml/configs/synth_hard.yaml --seed 1207 --n-accounts 12000 --out <tmp> --jobs 8`.
Seed 1207 is a development seed. Dataset `gen1.2.0-237aa2ca-s1207`, reference
`gen1.2.0-6a536f62-s4242`.

Measured on synthetic data (dataset `gen1.2.0-237aa2ca-s1207`). It shows the model
handles our generator. It says nothing about real people.

| Test | Check | Passed | Of | Result |
|---|---|---:|---:|---|
| T5a | Full history in all 7 layouts round-trips to the cent | 3,430 | 3,430 | PASS |
| T5b | Stored balance on the forecast date equals the generator's after each import | 6,682 | 6,682 | PASS |
| T5c | Every participant-week returns a forecast and a message | 6,682 | 6,682 | PASS |
| T5d | Saved record equals the batch row: warn, 7/14-day chance, P10/P50/P90 within 1 cent | 6,682 | 6,682 | PASS |
| T5d | Saved message equals the message from the generator's own rows | 6,682 | 6,682 | PASS |
| T5d | The 7 full-history imports give one message on the last forecast date | 490 | 490 | PASS |
| T5e | Every figure in a saved message (and the printout above it) matches its record: 118,614 figures | 6,682 | 6,682 | PASS |
| T5e | "Heads up" appears exactly when the rule fires | 6,682 | 6,682 | PASS |
| T5e | No "on track" under 60 days of history (394 forecasts under 60 days) | 6,682 | 6,682 | PASS |
| T5e | Every saved file names its dataset | 6,682 | 6,682 | PASS |

The panel has 490 participants: 70 per income type and 70 per layout. There are 16
forecast dates and 6,682 participant-weeks. The plan estimated about 6,700; late openers
join late.

The panel was also scored from its saved records at the one rule (0.10). It caught 82.3%
of 412 shortfalls 7 days ahead, with 0.37 false alarms per user per month over 5,286
user-weeks. P10–P90 coverage was 0.750. This score is not gated: T1–T4 are scored on the
whole set.

**Time.** The whole replay took 197 seconds (3 minutes 17 seconds) with `--jobs 8`. That
is well under the 30-minute line. A second run took 194 seconds and saved the same
records.

| Phase | Seconds |
|---|---:|
| Generate the 12,000-account set and draw the panel | 99 |
| Reference pool and calibration for the 16 dates | 13 |
| Replay (export, import, `run.py --save`, layout checks, T5a round trips) and batch road | 79 |
| Score from saved files and build the pack | 3 |

**Memory.** The main process peaked at 2.5 GB, because it generates the whole set once.
Workers receive only their share of the panel, and the largest peaked at 0.9 GB. All
processes together peaked at 9.7 GB, sampled every 5 seconds.

**The reading pack** has 28 participants, the first 4 of each income type by id. For
each, it shows a statement of the 30 days up to the first forecast and the first and last
saved messages. It also shows the first warning, which 15 of the 28 have.

## Tests

`ml/tests/test_pilot.py` has 9 tests and runs in about 26 seconds locally.

- A small replay of 7 participants (one per income type and one per layout) from a
  120-account set of the hard config, with seed 1207, on 2 dates. Every T5 row passes,
  and T5a has 49 of 49 files. The panel is one per type and per layout, with generated
  ids. The outputs and the pack are written. Participant folders hold only
  `transactions.csv`, `accounts.csv`, `dataset.json` and `forecasts/`.
- `--jobs 2` saves the same files as `--jobs 1`.
- The message check catches a wrong date, a wrong dollar figure, a flipped warning, and
  "on track" under 60 days.
- A short panel stops with the type and its count. A full 490 draw is 70 per type, 70
  per layout and 10 per cell, and the same seed gives the same draw. The pack is the
  first 4 of each type by id.
- **The two command lines.** For the same 7 participants, one per layout, each week's
  export goes through `python -m shortfall_ml.data.importers` and
  `python -m shortfall_ml.run --as-of <date> --save` as subprocesses. Each step runs the
  7 participants in parallel. The saved files equal the in-process replay's, byte for
  byte.

The full suite (`ml/tests` and `services/demo/tests`) gives 246 passed locally, and
`ml/tests` in Docker gives 193 passed. Table A from `ml/scripts/acceptance_table.py
--jobs 8` is identical to step 3's.

## Notes

- The plan's row 10 says `run.py` "keeps statistics for 8 dates". Since step 9a, its
  per-date caches are unbounded dicts. The replay still goes date by date, and with
  `--jobs` it preloads all 16 dates into every worker.
- The generator's bill descriptions include real insurer and carrier names, such as an
  auto-insurance payment and a wireless bill. They appear in exports and in the
  pack's statements, which are local only. This step adds no name. It is a generator
  issue for CO-A6, outside this step.
