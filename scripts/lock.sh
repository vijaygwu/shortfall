#!/usr/bin/env bash
# Regenerate the Python lock files (FR-A3; docs/plans/infra-lock-file.md).
#
#   scripts/lock.sh                      # after editing a pyproject.toml: keep every
#                                        # pinned version that still fits, add what is new
#   scripts/lock.sh --upgrade            # move everything to the newest allowed versions
#   scripts/lock.sh --upgrade-package statsmodels   # move one package
#
# Needs uv (https://docs.astral.sh/uv/), version 0.13 or later: `pip install uv`.
# The locks are universal: one file serves Linux (CI and Docker, x86_64 and aarch64) and
# macOS (the laptop), Python 3.12, with a hash for every wheel and sdist of each version.
# The existing lock is read as the preferred versions, so a rerun with nothing changed
# writes the same file. Extra arguments go to both compiles.
set -euo pipefail
cd "$(dirname "$0")/.."

common=(--universal --python-version 3.12 --generate-hashes
        --no-emit-package shortfall-ml --no-emit-package shortfall-demo
        --custom-compile-command "scripts/lock.sh")

uv pip compile requirements/dev.in -o requirements/dev.lock "${common[@]}" "$@"
# The runtime image gets a subset of dev.lock, at the same versions.
uv pip compile requirements/runtime.in -o requirements/runtime.lock -c requirements/dev.lock \
  "${common[@]}" "$@"
