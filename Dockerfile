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

FROM python:3.12-slim AS base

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

# Dependencies first, so code changes do not reinstall them. Empty stub packages
# stand in for the code while the dependencies install.
COPY ml/pyproject.toml ml/pyproject.toml
COPY services/demo/pyproject.toml services/demo/pyproject.toml
RUN mkdir -p ml/src/shortfall_ml services/demo/src/shortfall_demo \
 && touch ml/src/shortfall_ml/__init__.py services/demo/src/shortfall_demo/__init__.py \
 && pip install -e "ml[dev]" -e "services/demo[dev]" \
 && rm -rf ml/src services/demo/src

COPY ml ml
COPY services/demo services/demo
COPY scripts scripts
RUN pip install --no-deps -e ml -e services/demo \
 && mkdir -p data && chown -R app:app /app

USER app
CMD ["python", "-m", "pytest", "ml/tests", "-q"]


# ---------------------------------------------------------------------------
# runtime-build: install runtime dependencies and the two packages into a venv
# ---------------------------------------------------------------------------
FROM base AS runtime-build

RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

# Dependencies first: read the runtime dependency lists straight from the two
# pyproject.toml files (no dev extras; shortfall-ml itself comes from ./ml below).
COPY ml/pyproject.toml /src/ml/pyproject.toml
COPY services/demo/pyproject.toml /src/services/demo/pyproject.toml
RUN python - <<'EOF' > /tmp/requirements.txt
import tomllib
for path in ("/src/ml/pyproject.toml", "/src/services/demo/pyproject.toml"):
    with open(path, "rb") as f:
        for dep in tomllib.load(f)["project"]["dependencies"]:
            if not dep.startswith("shortfall-"):
                print(dep)
EOF
RUN pip install -r /tmp/requirements.txt

# Then the code, as regular (non-editable) installs; the source tree is not shipped.
# Finally drop what a server never needs: the libraries' own test suites (~130 MB,
# mostly pandas/scipy/statsmodels) and pip itself.
COPY ml /src/ml
COPY services/demo /src/services/demo
RUN pip install --no-deps /src/ml /src/services/demo \
 && find /opt/venv/lib/python3.12/site-packages -type d -name tests -prune -exec rm -rf {} + \
 && pip uninstall -y pip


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
