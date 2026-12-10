# Plan: one Python lock file for the laptop, CI and Docker (FR-A3)

Date: 2026-12-10 · Status: done, pending review · Branch: `infra/lock-file`

FR-A3 in `cross-fraud-and-risk.md`, the Python part of its step 1. Before this branch,
every install resolved the `pyproject.toml` version ranges on the day it ran, so the
laptop, CI and the Docker images could each get different versions, and a bad upstream
release could reach any of them. Now all of them install one hashed lock. All data is
synthetic.

## What changed

1. **`requirements/dev.lock`** (147 pins) and **`requirements/runtime.lock`** (46 pins),
   compiled by `uv pip compile` from `requirements/dev.in` and `requirements/runtime.in`.
   - *Universal*: one file for Linux (CI on x86_64, Docker on aarch64) and macOS (the
     laptop), Python 3.12. Platform-only packages carry markers (`appnope` on macOS,
     `pywinpty` and `colorama` on Windows, `greenlet` on the usual CPUs).
   - *Hashed*: every wheel and sdist of each pinned version, installed with
     `pip install --require-hashes`, so a replaced file on the index fails the install.
   - *Two files, one set of versions*: `dev.lock` is the laptop venv, CI and the Docker
     `dev` image (`test`, `app`, `jupyter`, `gate`): both packages' runtime and dev
     dependencies. `runtime.lock` is the image Railway builds: runtime dependencies only,
     compiled with `dev.lock` as a constraint, so each version equals its `dev.lock` pin.
   - *The build backend is locked too* (`setuptools`, `wheel`), and our two packages are
     installed with `--no-deps --no-build-isolation`. Nothing is resolved or fetched
     outside the lock. The runtime image removes setuptools, wheel and pip at the end.
   - *Versions as the Docker images had them*: the first compile was constrained to
     `pip freeze` of the existing `shortfall:dev` image. Every one of its 142 versions is
     kept, and `runtime.lock` equals the `shortfall:demo` image's venv. So results move as
     little as possible: on Linux nothing changes. The laptop venv moved 2 packages
     (`filelock` 4.3.3 to 4.4.0, `platformdirs` 4.14.9 to 4.14.10) and gained setuptools
     and wheel. numpy 2.0.2, pandas 2.2.3, scipy 1.18.1 and statsmodels 0.14.6 were
     already the same on both.
2. **`Dockerfile`**: the `dev` stage installs `requirements/dev.lock` (the empty stub
   packages are gone), the `runtime-build` stage `requirements/runtime.lock` (the
   `tomllib` script that read the ranges out of the `pyproject.toml` files is gone).
3. **`.github/workflows/ci.yml`**: the `test` and `demo` jobs install `dev.lock` the same
   way, and the pip cache keys on it. The `docker` job is unchanged: it builds from the
   lock through the Dockerfile.
4. **`.railway/railway.ts`**: `requirements/runtime.lock` joins `watchPatterns`, so a
   lock change rebuilds the demo. Nothing else in the Railway config changes.
5. **`ml/tests/test_lock.py`**, the check (offline, in CI and in the container):
   - every runtime and dev dependency in the two `pyproject.toml` files is in `dev.lock`,
     and every runtime one in `runtime.lock`, at a version inside its declared range;
   - `runtime.lock` is a subset of `dev.lock` at the same versions;
   - the environment running the tests has exactly the `dev.lock` versions (markers
     applied). This is what catches a laptop venv not updated after the lock moved.
6. **A `gate` service for the `test` container.** It runs `python -m shortfall_ml.eval.gate --out /out` in the `test`
   image with no network, `/out` mounted from `GATE_OUT`, a folder outside the repo. The
   command is in `ml-gate.md` ("Where the gate runs") and the `eval/gate.py` docstring. The
   gate's logic is unchanged. The gate itself still runs on the laptop: it peaks at about
   28 GB across 8 jobs, and Docker's VM here has 8 GB, so the service needs Docker's memory
   raised to 32 GB or more first.
7. **README** setup installs the venv from the lock.

## How to regenerate

```bash
pip install uv                              # 0.13 or later; not needed to install
scripts/lock.sh                             # after editing a pyproject.toml
scripts/lock.sh --upgrade-package statsmodels   # move one package
scripts/lock.sh --upgrade                   # move everything to the newest allowed
```

The existing lock is read as the preferred versions, so a rerun with nothing changed
writes the same files, and an edit moves only what it must. Commit both locks with the
`pyproject.toml` change, then update the laptop venv:

```bash
ml/.venv/bin/pip install --require-hashes -r requirements/dev.lock
```

A version move that changes any gate digit goes in its own pull request, with the
re-measured numbers, like any change that moves the seed-42 pin.

## Results

Table A (`ml/scripts/acceptance_table.py --jobs 8`, seeds 1207 and 11–17, never
`--held-out`), all synthetic.

**Laptop after the lock against the baseline** (`names_table_a.md`, before the branch):
identical, every digit. No version that matters moved on the laptop.

**Laptop against the Docker `test` container, both from the lock:** every simulation
column is identical (accounts, forecasts, shortfalls, caught, share caught, false
alarms, coverage, mean error, repeat last week). Six ETS cells differ:

| Row | Column | Laptop | Docker |
|---|---|---|---|
| Control | ETS: mean error | $614 | $613 |
| Freelance | ETS: mean error | $983 | $984 |
| `income_drop` | ETS: mean error | $567 | $566 |
| `job_loss` | ETS: mean error | $631 | $632 |
| `pay_delay` | ETS: caught at the same false-alarm rate | 55.0% | 54.7% |
| `new_bill` | ETS: mean error | $669 | $668 |

**So the lock does not, by itself, make the ETS figures agree.** With identical versions
the remaining difference is numpy's linear algebra library: the macOS arm64 wheel links
Apple's Accelerate, the Linux wheel OpenBLAS (`numpy.show_config()`). ETS's fitted
parameters move in the last digits with it. The same cause explains the $957 (laptop)
against $959 (container) freelance ETS figure on seed 42 that `test_gate.py` leaves
out of its pin. The two environments still disagree there, so **the ETS column stays out
of the pin**, and the gate is stated from the laptop, where the rehearsals ran. The bar holds in both:

| Test | Baseline | Laptop, locked | Docker, locked |
|---|---|---|---|
| T1 (13 Table A rows: caught ≥ 60%, false alarms ≤ 1.0 / user / month) | 13/13 | 13/13, same digits | 13/13, same digits |
| T2 (simulation catches more than ETS at the same false-alarm rate) | 13/13 | 13/13 | 13/13 (`pay_delay` ETS 54.7% against 82.5%) |
| T3 control coverage, 0.75–0.85 | 0.821 | 0.821 | 0.821 |
| T4a control coverage by type, 0.75–0.85 | 0.773–0.841 | same | same |
| T4b freelance mean error, seed 42, ≤ $814 | $801 | $801 | $801 (the pin in `test_gate.py` passes) |

Tests (`ml/tests` and `services/demo/tests`, 4 of them new in `test_lock.py`): 274 passed
locally and 274 passed in the `test` container. The runtime image builds from
`runtime.lock`, starts its CLI, imports both packages, and ships no pip or setuptools.

## Notes

- **The Docker Table A run took 53 minutes** against 78 seconds on the laptop, while
  another container was using the same 8 GB Docker VM. The VM's 8 GB is also why the gate
  stays on the laptop (it peaks at about 28 GB).
- **Still open in FR-A3:** an npm lock file for `.railway`, actions pinned by commit,
  base images pinned by digest, and update pull requests. The base image
  `python:3.12-slim` also supplies pip and Python itself, so a new 3.12 patch can still
  arrive on rebuild until it is pinned by digest.
- **Making ETS agree too** would need the same BLAS on both: run on the laptop inside the
  container (as recommended above), or install numpy's OpenBLAS macOS wheel on the
  laptop. Neither is done here.
