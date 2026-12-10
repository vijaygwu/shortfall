# Plan: the payment-app layout gives the same message (Stage A step 6)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/payment-layout`, based on `ml/exporters`

Stage A's step 6 (stage-a-concierge-forecasts.md, section 10; finding 10; T5d's
payment-app line). All data synthetic.

## Cause

The payment-app layout (`L6`) has no description column. The importer rebuilds one from
the transaction type, the notes and the sender or receiver, so every description starts
with the type: "Card Purchase POS DEBIT ALDI 29693". The cleanup rules strip bank
prefixes only at the start, so that purchase gave the merchant "CARD PURCHASE POS DEBIT
ALDI" in `L6` and "ALDI" everywhere else. Then the detector found different streams, and
the message differed.

## Change

`clean/merchants.py`: `_APP_TYPE` takes a leading payment-app transaction type off
before the other rules run: card purchase, deposit received, payment sent or received,
transfer sent or received, and peer-to-peer sent or received. None of the generator's
descriptions starts with one of those (checked on 300 accounts of the hard config), so
no other layout changes. The importer is unchanged.

## Tests

`ml/tests/test_payment_layout.py`, 5 tests:

- **One message in all 7 layouts**, for 3 synthetic accounts: write, import with the
  importer's own command line, and forecast with `run.py`. The detected streams
  (merchant, kind, cadence) and the message are the same in every layout. On the
  branch's base the `L6` streams differ for all 3 accounts.
- **Each `L6` description cleans to the same merchant** as the original, although every
  one is rebuilt.
- **The refresh fix is pinned.** Week 1's export misses a purchase that had not posted.
  Week 2's export has it. After both imports the purchase is stored once, and nothing
  else is counted twice.

159 ML tests pass in the repo's `test` container.

This doesn't change the forecast on generated data: no generated description starts
with a payment-app type, so Table A is unchanged.
