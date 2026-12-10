# Plan: faster tests after step 9a

Date: 2026-12-10 · Status: done locally, CI unchanged, pending review · Branch: `ml/test-speed`, based on `ml/one-pool` (#14)

Step 9a made the tests build the reference calibration for real, which costs about 3
seconds a date. Locally the suite went from 40 seconds to 133, and CI's test job went from
10½ minutes to 14.

## Changes

1. **`score_seeds` reuses this process's cache.** With `--jobs` over 1, it worked out the
   reference pool and calibration for every forecast date in new processes, even dates
   the calling process already had. Now it works out only the missing dates and hands
   every date to the workers. Results are the same: the numbers come from the same
   function and are only copied (`forecast/reference.py`, `cached_dates`).
2. **The jobs test uses 110 days**, which gives 6 forecast dates instead of 16: enough to
   split one seed three ways and still check that the rows are the same.
3. **The report fixture runs with `--jobs 4`.** Results do not depend on jobs (tested), and
   the reference dates are worked out in parallel.

No forecast number changes, and no test is dropped or weakened.

## Measured

| | Before | After |
|---|---|---|
| Local suite (206 tests) | 133 s | 66 s |
| CI test job | 13 min 55 s (#14) | 14 min 32 s (#18): no gain |

**CI did not get faster.** The local gain comes from parallel work and from not
repeating it across processes; CI's runner has few cores, and the job's time is spent
elsewhere. Where it goes has not been measured yet: the next step is `--durations=20`
in the CI job, then a decision on what to cache.
