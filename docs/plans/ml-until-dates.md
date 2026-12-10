# Plan: check every "until" date exactly (T5e)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/until-dates`

This closes the "until" gap in step 10's T5e (`ml-pilot.md`, "Two limits of T5e"; T5e in
`stage-a-concierge-forecasts.md`, section 2). All data synthetic.

## Why

A warning can end "Moving a bill or holding back spending until <day> would help." The
check could not always confirm that day. The forecast record (`ml-forecast-record.md`)
kept only the first expected pay. When that pay fell before the short day, the check only
confirmed that the "until" day came after the short day. This happened for 569 dates at
real size, so a wrong pay date there would have passed.

## How the message picks the day

`messages/weekly.py`, `weekly_message`:

1. `pay` is every scheduled flow of kind `income` from `scheduled_flows(streams, first
   day, 35)`. That is the account's detected streams over 35 days from the forecast's
   first day (`pay_lookahead_days`, default 35). It includes lost-pay handling: a pay
   stream overdue by more than one period plus its tolerance is not scheduled.
2. The message adds "until <day>" only to a dated warning: `alert` is on and
   `first_short` is set. `first_short` is the first day whose unrounded P10 is below $0,
   and it is the day the message names after "around".
3. The "until" day is the earliest `pay` date strictly after `first_short`. If there is
   none, the sentence has no "until".

So the day depends on two things: the expected pay dates in the 35-day window, and the
short day. The message already shows the short day, and T5e checks it against the
record's P10s.

## What changed

1. **The record keeps every expected pay** (`run.py`). `quoted_flows` returns the bills,
   the quoted pay, and now every expected pay in the window, sorted by date as before.
   `forecast_record` adds two keys:
   - `pay_expected`: merchant, signed amount and date of each expected pay in the pay
     window, by date. `pay_quoted` is still its first entry.
   - `pay_window_days`: 35 (`run.PAY_WINDOW_DAYS`, the message's default).

   The record has no version field. Its convention is to add keys, not change them, so
   no version is bumped. Every old key keeps its meaning, and a reader of an older record
   treats a missing `pay_expected` as unknown. Message wording and forecast numbers do
   not change.
2. **T5e checks the day exactly** (`eval/pilot.py`, `check_message`). For a dated
   warning, it finds the record day the message names as short. Then it takes the first
   `pay_expected` date after that day:
   - "until <day>" must be that date. A date one day off fails.
   - A warning with no "until" must have no such pay. If there is one, the message
     should have said it, and the check fails.
   - It also checks that `pay_quoted` equals the first entry of `pay_expected`.
   - A record saved without `pay_expected` keeps the old check: exact when the quoted
     pay falls after the short day, after the short day otherwise.

   `check_message` now also returns `until_exact` (the "until" dates checked exactly) and
   `until_bad` (those that were wrong). The T5e note in `t5.md` gives both, beside the
   order-only count, which should now be 0.

## Tests

- `test_pilot.py`, 3 new tests on a hand-made record and message. In it, the first pay
  (Jul 31) falls before the short day (Aug 2) and the next pay (Aug 14) falls after the
  14 days:
  - "until Fri Aug 14" passes and is counted as exact, not order-only. "Sat Aug 15" and
    "Thu Aug 13" fail. So does a warning with no "until" when the Aug 14 pay is in the
    record.
  - A message with no "until" is unaffected: a warning with no pay after the short day,
    and an "on track" message, both pass with no "until" counted.
  - A record without `pay_expected` is still read, and its "until" counts as order-only.
- `test_forecast_record.py`: the key set now includes the two keys. A new test checks
  that `pay_expected` equals the scheduled income over 35 days, that `pay_quoted` is its
  first entry, and that all of it falls inside the window.
- The small replay in `test_pilot.py` still passes every T5 row with the new check.

The full suite (`ml/tests` and `services/demo/tests`) gives 274 passed, both locally and in
the repo's `test` container.

## Results at real size

The command was step 10's, from the repo root:
`PYTHONPATH=ml/src ml/.venv/bin/python -m shortfall_ml.eval.pilot --config ml/configs/synth_hard.yaml --seed 1207 --n-accounts 12000 --jobs 8 --out <tmp>`.
Dataset `gen1.3.0-237aa2ca-s1207`, reference `gen1.3.0-6a536f62-s4242`. Generator 1.3.0
(`ml-invented-names.md`) changed only names since step 10's 1.2.0 run, so the counts
below are on the same accounts and dates.

Measured on synthetic data. It shows the message matches its record on our generator. It
says nothing about real people.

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

**"Until" dates.** 1,499 were checked exactly, and 0 were wrong. 0 were left to order
only. Scored with the old check, the same files give 930 exact and 569 order-only: the
569 the old check could not pin down now pass exactly. Another 635 dated warnings have
no "until", and each was checked to have no expected pay after its short day.

The figure count is unchanged at 118,614. The 569 order-only dates were already counted
as figures, and a warning with no "until" adds a check only when it fails.

The replay took 224 seconds with `--jobs 8`. The main process peaked at 2.7 GB, and the
largest worker at 0.94 GB.

## Table A

Unchanged. `ml/scripts/acceptance_table.py --jobs 8`, run after the pilot, writes the same
file as after `ml-invented-names.md`, byte for byte. This change touches no forecast
number.

## Notes

- The check finds the "until" day from the short day the message names. T5e already
  checks that day against the record. A P10 that rounds to $0.00 can tie with the
  first day below $0, and T5e accepts either day there. The "until" day is then worked
  out from the named day, which is the one the message used.
- `pay_window_days` records the window `run.py` uses. `weekly_message` takes it as an
  argument with the same default, and nothing passes another value today. If one ever
  does, both must change together.
