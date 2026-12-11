#!/bin/bash
# Run the four jobs of .github/workflows/ci.yml in Docker on one commit, for when
# GitHub Actions cannot run (for example, a billing block). Same steps as ci.yml:
#   test            data guard, notebooks without outputs, ml tests, notebook run
#   demo            demo tests, seed and daily against a throwaway Postgres
#   docker          build the runtime image and start its CLI
#   railway-config  type-check .railway/railway.ts
# Differences from GitHub: Apple Silicon instead of Linux x86, and node:22 is not pinned.
# Fake customers and fake money only; the Postgres password is a throwaway.
#
#   scripts/local-ci.sh <commit> [log-dir]
#
# Prints one line, "<sha> test=pass demo=pass docker=pass railway-config=pass",
# and exits 0 only if every job passed. Logs go to log-dir (default: a temp folder).
set -u
export PATH="$HOME/.docker/bin:$PATH"
[ $# -ge 1 ] || { echo "usage: $0 <commit> [log-dir]" >&2; exit 2; }
REPO=$(git -C "$(dirname "$0")/.." rev-parse --show-toplevel) || exit 2
git -C "$REPO" fetch -q origin
SHA=$(git -C "$REPO" rev-parse --verify "$1^{commit}") || exit 2
S=${SHA:0:7}
LOGS=${2:-$(mktemp -d -t local-ci)}; mkdir -p "$LOGS"
WT=$(mktemp -d -t local-ci-wt); rmdir "$WT"
git -C "$REPO" worktree add -q --detach "$WT" "$SHA" || exit 2
NET=ci-net-$S; PG=ci-pg-$S
cleanup() {
  docker rm -f $PG >/dev/null 2>&1; docker network rm $NET >/dev/null 2>&1
  git -C "$REPO" worktree remove --force "$WT" >/dev/null 2>&1
}
trap cleanup EXIT
cd "$WT"

# job: test
( set -e
  git ls-files -z | xargs -0 "$REPO/ml/.venv/bin/python" scripts/check_no_data.py
  docker build -q --target dev -t shortfall-ci:dev-$S . >/dev/null
  docker run --rm --network none shortfall-ci:dev-$S sh -c '
    set -e
    python - <<PY
import glob, sys, nbformat
bad = [p for p in glob.glob("ml/notebooks/*.ipynb")
       if any(c.get("outputs") for c in nbformat.read(p, 4).cells if c.cell_type == "code")]
sys.exit(f"notebooks with outputs: {bad}" if bad else 0)
PY
    python -m pytest ml/tests -q -p no:cacheprovider
    jupyter nbconvert --to notebook --execute ml/notebooks/01_stage_a_forecast.ipynb \
      --output-dir /tmp/nbout --ExecutePreprocessor.timeout=1800'
) > "$LOGS/$S-test.log" 2>&1 && R_test=pass || R_test=FAIL

# job: demo (throwaway Postgres on its own network; the compose demo database is untouched)
docker network create $NET >/dev/null
docker run -d --rm --name $PG --network $NET -e POSTGRES_USER=shortfall \
  -e POSTGRES_PASSWORD=shortfall-ci -e POSTGRES_DB=shortfall \
  postgres:18@sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328 >/dev/null
for i in $(seq 60); do docker exec $PG pg_isready -U shortfall -d shortfall >/dev/null 2>&1 && break; sleep 2; done
( set -e
  U=postgresql://shortfall:shortfall-ci@$PG:5432/shortfall
  docker run --rm --network $NET -e DATABASE_URL=$U -e TEST_DATABASE_URL=$U -e DEMO_CUSTOMERS=5 \
    shortfall-ci:dev-$S sh -c '
    set -e
    python -m pytest services/demo/tests -q -p no:cacheprovider
    shortfall-demo seed --reset
    shortfall-demo daily'
) > "$LOGS/$S-demo.log" 2>&1 && R_demo=pass || R_demo=FAIL

# job: docker
( set -e
  docker build -q --target runtime -t shortfall-ci:rt-$S . >/dev/null
  docker run --rm shortfall-ci:rt-$S shortfall-demo --help
  docker run --rm shortfall-ci:rt-$S python -c "import shortfall_demo.db, shortfall_ml"
) > "$LOGS/$S-docker.log" 2>&1 && R_docker=pass || R_docker=FAIL

# job: railway-config
( set -e
  docker run --rm -v "$WT":/w -w /w node:22 sh -c \
    'npm ci --no-audit --no-fund --ignore-scripts && npm run typecheck'
) > "$LOGS/$S-railway.log" 2>&1 && R_railway=pass || R_railway=FAIL

echo "$SHA test=$R_test demo=$R_demo docker=$R_docker railway-config=$R_railway (logs: $LOGS)"
[ "$R_test$R_demo$R_docker$R_railway" = passpasspasspass ]
