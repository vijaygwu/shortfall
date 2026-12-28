# syntax=docker/dockerfile:1
#
# Two images from one file, both Python 3.12 (the version CI uses), both non-root:
#
#   --target dev      shortfall_ml + shortfall_demo with dev extras, pytest and Jupyter.
#                     Used by docker-compose for tests, the CLI and the notebook.
#   runtime (last)    only the runtime dependencies of shortfall-ml and shortfall-demo,
#                     running the demo web app. This is what Railway builds: it builds
#                     the last stage, so `runtime` must stay the final stage in this file.
#
# Data is never copied in (see .dockerignore): mount ./data at /app/data.

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLCONFIGDIR=/tmp/matplotlib

RUN useradd --create-home --uid 1000 app
WORKDIR /app


# ---------------------------------------------------------------------------
# dev: editable installs with dev extras (pytest, Jupyter, nbconvert, httpx...)
# ---------------------------------------------------------------------------
FROM base AS dev

# Dependencies first, so code changes do not reinstall them: every version and hash
# comes from requirements/dev.lock (FR-A3; regenerate with scripts/lock.sh), the same
# file CI and the laptop venv install from. The lock is copied with its folder because
# a test (ml/tests/test_lock.py) checks it against the two pyproject.toml files.
COPY requirements requirements
RUN pip install --require-hashes -r requirements/dev.lock

# Then the code, editable, with no dependency resolution and the locked setuptools.
COPY ml ml
COPY services/demo services/demo
COPY scripts scripts
RUN pip install --no-deps --no-build-isolation -e ml -e services/demo \
 && mkdir -p data && chown -R app:app /app

USER app
CMD ["python", "-m", "pytest", "ml/tests", "-q"]


# ---------------------------------------------------------------------------
# runtime-build: install runtime dependencies and the two packages into a venv
# ---------------------------------------------------------------------------
FROM base AS runtime-build

RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

# Dependencies first, from requirements/runtime.lock: the runtime subset of dev.lock
# (no dev extras), at the same versions and with hashes (FR-A3).
COPY requirements/runtime.lock /src/requirements/runtime.lock
RUN pip install --require-hashes -r /src/requirements/runtime.lock

# Then the code, as regular (non-editable) installs with no dependency resolution; the
# source tree is not shipped. Finally drop what a server never needs: the libraries' own
# test suites (~130 MB, mostly pandas/scipy/statsmodels), the build tools and pip itself.
COPY ml /src/ml
COPY services/demo /src/services/demo
RUN pip install --no-deps --no-build-isolation /src/ml /src/services/demo \
 && find /opt/venv/lib/python3.12/site-packages -type d -name tests -prune -exec rm -rf {} + \
 && pip uninstall -y setuptools wheel pip

# ---------------------------------------------------------------------------
# runtime: the demo web app. Keep this the LAST stage (Railway's default target).
# ---------------------------------------------------------------------------
FROM base AS runtime

ENV PATH=/opt/venv/bin:$PATH \
    PORT=8000
COPY --from=runtime-build /opt/venv /opt/venv
# /app/data holds the SQLite file when DATABASE_URL is unset (local runs only).
RUN mkdir -p /app/data && chown -R app:app /app

USER app
EXPOSE 8000
CMD ["shortfall-demo", "web"]
