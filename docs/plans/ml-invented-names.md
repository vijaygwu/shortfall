# Plan: invented names everywhere in generated data (generator 1.3.0)

Date: 2026-12-10 · Status: done, pending review · Branch: `ml/invented-names`

CO-A6, finding 1 (`cross-compliance.md`), decided 2026-12-10: replace every real company
or brand name in generated data with an invented one. Generator 1.2.0 had already replaced
two lenders and five financial strings (`ml-dataset-id.md`). This finishes the sweep. All
data synthetic.

## What changed

1. **Names** (`data/synth.py`, `data/scenarios.py`). Only strings change: every list keeps
   its length and order, so each random draw picks the same position and the random stream
   does not move. Each real name became a plainly invented one, by category:

   | Category | Now |
   |---|---|
   | Ride-share, delivery and grocery-shopper platforms (payouts, instant pay, the food-delivery purchase) | `RIDEHOP`, `PLATEDROP`, `WHEELMATE`, `BASKETRUN` |
   | Person-to-person transfer network (transfers in, one of three rent descriptions) | `PEERWIRE FROM …`, `PEERWIRE TO LANDLORD` |
   | Phone carriers | `LARKSPUR WIRELESS PAYMENT`, `TIDEWAVE AUTOPAY`, `CEDARLINK MOBILITY BILL`, `PEBBLETON WIRELESS` |
   | Utilities (the generic city utility stays) | `VALLEYGRID WEB ONLINE`, `STONEBRIDGE ENERGY PAYMENT` |
   | Car insurers | `HARBORSHIELD`, `TRUEWIND` |
   | Video and music streaming (and their stream keys) | `REELHAVEN.COM` (`streaming-video`), `TUNEMEADOW USA` (`streaming-music`) |
   | Gym chain | `IRONPINE FITNESS CLUB FEES` |
   | Grocery, fuel, fast food, coffee, online marketplace, pharmacy and discount retailers | `GRANARY SUPERCENTER`, `HOLLOWAY FOODS`, `THRIFTLEAF`, `MILEPOST FUEL`, `KETTLE CREEK GAS`, `LOOP STOP`, `PATTY PALACE`, `BEANLOFT STORE`, `BAZAARLY MKTPL`, `HEARTWOOD/PHARMACY`, `LANTERN GOODS`, `NICKEL DEPOT`, `NIGHTOWL MART` |
   | Car repair and lab shocks (also the auto-parts shock in `shock_cluster`) | `GEARHOUSE AUTO PARTS`, `WRENCHWORKS AUTO SERVICE`, `LABMARK DIAGNOSTICS` |
   | Card reader's merchant prefix | `QD *CORNER TACO TRUCK` (1.2.0 had dropped the prefix; an invented one keeps the cleaner's prefix rule tested on generated data) |
   | Pay-later providers (`bnpl` scenario) | `PEBBLEPAY`, `TALLYLATER`, `FOURFOLD` |

   Already invented in 1.2.0 and kept: the payment processor's payout, the app store's
   bill, the two car lenders, the auto lender and the hospital in `new_bill`. Employers,
   clients and property names were invented or generic already.
2. **Cleaning** (`clean/merchants.py`). The real card-reader prefix rule becomes
   `_CARD_READER` for the invented `QD *` prefix. The aliases map the two invented chains
   whose descriptions carry a suffix (`GRANARY SUPERCENTER` to `GRANARY`,
   `HEARTWOOD/PHARMACY` to `HEARTWOOD`); a no-op alias is gone. Docstring examples use the
   new names, as does `data/schema.py`.
3. **Version.** `GENERATOR_VERSION` 1.3.0: a minor bump under ML-S13, as for 1.2.0, since
   descriptions change and amounts and dates do not. New checksums in
   `ml/tests/data_checksums.json`; the 1.2.0 entry is kept. Config hashes do not change, so
   the ids are `gen1.3.0-3bf9e9a2-s42` (standard set) and `gen1.3.0-6a536f62-s4242`
   (reference population); `ml/tests/test_gate.py` pins both.
4. **Tests.** The brand fixtures in the cleaner, importer, recurring, payment-layout and
   scenario tests use the invented names. The old test that listed removed names is
   replaced by a behaviour test: 200 accounts of the standard and the hard config clean to
   exactly 69 and 90 merchants, with no `UNKNOWN`, no digits, one key per recurring
   stream, and every key's first word in a reviewed list of invented or plain words. A new
   name fails it until it is added to that list.

Not in scope: the importer's layout names (CO-A6, finding 2, still open) and demo display
names (finding 3). The demo shows the generator's descriptions and needed no change; a
sweep of `services/demo` found no brand names.

## How it was judged

Before and after on the same machine: a structural comparison of the generated data, the
full Table A (`ml/scripts/acceptance_table.py --jobs 8`) and the seed-42 standard-set rows.

## Results

- **Data.** On the standard set (seed 42), two hard development sets (1207, 11) and the
  reference population: transaction ids, accounts, dates, amounts, opening balances,
  recurring labels and scenario labels identical. Old and new merchant keys map one to one
  (the same partition of transactions): 69 merchants from 156,812 descriptions on the
  standard set, as before; 90 on the hard sets.
- **Table A identical.** Apart from the dataset ids, the before and after reports match to
  the last digit. T1 13 of 13; T2 13 of 13; T3 control coverage 0.821 (band 0.75–0.85);
  T4a freelance control coverage 0.773; T4b freelance mean error on the standard set $801
  (guard $814). Every pinned seed-42 row is unchanged.
- Tests: 217 pass in the test container (`ml/tests`); the demo is not touched.
