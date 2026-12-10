# Plan: the short-history message (Stage A step 7)

Date: 2026-12-10 · Status: done · Branch: `ml/short-history` (from `ml/one-rule`)

Stage A's step 7 (stage-a-concierge-forecasts.md, section 10; decision 6, decided: the
wording as proposed in section 4, with 60 days as the line). All data synthetic.

## Changes

1. **The message knows how much history it has.** `messages/weekly.py`:
   `weekly_message` takes `history_days` and `balance_today`, both defaulting to None.
   None means no short-history handling, so a caller that passes nothing gets today's
   message. The line is the named constant `SHORT_HISTORY_DAYS = 60`.
2. **Under 60 days, when the rule does not fire**, the message is:

   ```
   Your money forecast for Fri Oct 16 to Thu Oct 29:

   - I have 6 days of your history. I need about 60 to learn your bills and pay.
   - Balance today: $2,628.
   - No regular paycheck detected; your income here is irregular.

   I can't yet say whether the next two weeks are safe.
   ```

   This holds whatever the 14-day chance is, so "on track for the next 7 days" (step 3)
   never appears under 60 days either. `balance_today` is required here; leaving it out
   raises an error rather than printing a message without it.
3. **Under 60 days, when the rule fires**, the history line is added as the first bullet
   of the normal warning. Everything else is the normal warning, unchanged.
4. **`run.py` passes it.** `history_days=len(balances)`, the number `run.py` already
   reports, and the balance on the forecast date. The render's warning line uses the
   constant; its wording is unchanged. Nothing else in `run.py` changes (step 4 works on
   `--save` and the dataset line in parallel).
5. **The demo passes it too.** Its default history is 120 days and every customer starts
   on the first day, but `DEMO_HISTORY_DAYS` can be set lower, and a demo test already
   seeds with 40. `refresh` passes the days from each customer's first transaction to
   today and the balance today.

**How days are counted.** As `run.py` counts them: from the day of the first transaction
to the forecast date, both included. A forecast made on the day of the first transaction
has 1 day of history. 60 or more is long history.

**Where the plan's block and today's structure differ, and what was chosen.**

- The decided sentences are verbatim: the history line, "Balance today", and the closing.
- The block shows no bill line because none was known in its example ("No bill and no
  pay is known yet"). When bills are known under 60 days, the "Bills coming up" line is
  kept, above the pay line, as in the normal message.
- The block drops the likely and bad-case low points and both chances. They stay dropped
  when the rule does not fire. When it fires, the normal warning keeps them, as decided.
- "1 day", not "1 days", when there is a single day of history.

## Tests

- `test_messages.py`, on the toy rent-and-pay account: under 60 days with no warning (the
  four lines and the closing, no "on track", no "Heads up"); under 60 days with a warning
  (exactly the normal warning with the history line inserted first); under 60 days with
  only the 14-day chance high, at 1, 30 and 59 days (no "on track"); 60, 61 and 400 days
  give the same message as no history passed; a missing balance raises.
- `test_run.py`: `run.py` on day 30 of an imported account reports 30 days, and its
  message has the history line and no "on track".
- `test_jobs.py` (demo): seeded with 40 days, every message has the history line and none
  says "on track"; seeded with 90 days, none mentions history.
- Locally: 228 passed (ML and demo). In the repo's `test` container: 175 ML tests passed.

## Effect on late openers

On the eight development seeds (Table A's recipe: `synth_hard.yaml`, seeds 1207 and 11–17,
500 accounts each, simulation at 1,000 paths, the one rule at 0.10), a throwaway script
(not committed):

1. ran `eval.scenarios.score_seeds` and kept the simulation's rows inside a `cold_start`
   window: 3,056 forecasts, 189 eligible shortfalls within 7 days (as Table B counts);
2. took each account's first transaction from the generated set and counted its days of
   history as above: 1 to 40 on every cold-start forecast;
3. built each forecast's message with the real `weekly_message`, from that row's own 7-day
   and 14-day chance, and looked for "on track". Bills, pay and low points cannot make a
   message say "on track" or not, so the script left them out.

| Message | Shortfalls right after "on track" (of 189) |
|---|---|
| `main` before step 3 (neither chance warns) | 83 |
| Step 3, no history passed | 116 |
| Step 7 | **0** |

The plan quotes 86, measured on an earlier forecast (step 8 has since changed the
forecast); this method gives 83 on today's. The count
rose to 116 with step 3, because a shortfall the 14-day chance had caught now reads "on
track for the next 7 days". Step 7 takes it to 0: no cold-start forecast has 60 days, so
none of the 3,056 messages says "on track".

## Table A

Unchanged: this step changes only the message's words. `ml/scripts/acceptance_table.py
--jobs 8` writes a file identical, byte for byte, to step 3's. Nothing to accept.
