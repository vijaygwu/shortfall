# Stage A runtime: the shortfall_ml package, its tests and the notebook, on Python 3.12
# (the same version CI uses). Data is never copied in: mount ./data at /app/data.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MPLCONFIGDIR=/tmp/matplotlib

RUN useradd --create-home --uid 1000 app
WORKDIR /app

# Dependencies first, so code changes do not reinstall them.
COPY ml/pyproject.toml ml/pyproject.toml
RUN mkdir -p ml/src/shortfall_ml && touch ml/src/shortfall_ml/__init__.py \
 && pip install -e "ml[dev]" \
 && rm -rf ml/src

COPY ml ml
COPY scripts scripts
RUN pip install --no-deps -e ml && mkdir -p data && chown -R app:app /app

USER app
CMD ["python", "-m", "pytest", "ml/tests", "-q"]
