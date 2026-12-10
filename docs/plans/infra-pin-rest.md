# Plan: pin the rest — npm, actions, base images, update pull requests (FR-A3)

Date: 2026-12-10 · Status: done, pending review · Branch: `infra/pin-rest`

FR-A3 in `cross-fraud-and-risk.md`, the rest of its step 1 (`infra/pin-and-lock`). The
Python part is `infra-lock-file.md`. Before this branch the npm install resolved on the
day it ran, every action was pulled by a movable tag (`@v4`, `@v5`, `@v1`) and both base
images by a movable tag (`python:3.12-slim`, `postgres:18`). A tag can be moved to other
code at any time, by its owner or by whoever takes over their account. Now each of them is
fixed to one content hash, and a hash changes only through a reviewed pull request. No
Python lock, forecast code or config changed. All data is synthetic.

## What changed

1. **npm lock: `package-lock.json`** (lockfile version 3) beside the existing root
   `package.json`, which holds the two exact versions: `railway` 3.20.3 (the 3.20.x types
   `.railway/railway.ts` is written against) and `typescript` 5.9.3. The lock adds their
   two transitive packages (`graphql` 16.15.0, `@graphql-typed-document-node/core`
   3.2.0); each of the four has a `sha512` integrity hash. No package declares an install
   script. Generated with `npm install --package-lock-only --ignore-scripts` (npm 10.9.9,
   Node 22, in `node:22-slim`; there is no Node on the laptop). `node_modules/` was
   already ignored by git and by Docker.
2. **CI `railway-config` job** installs with `npm ci --ignore-scripts`: exactly the lock,
   failing if it and `package.json` disagree, running no package's scripts. Then
   `npm run typecheck` (`tsc --noEmit -p .railway`) as before.
3. **Actions pinned by commit** in `ci.yml` and `railway-config.yml`, with the version as a
   comment (the commit each major tag pointed at on 2026-12-10, so nothing the workflows
   run changes):

   | Action | Tag before | Commit | Same commit as |
   |---|---|---|---|
   | `actions/checkout` | `v4` | `11d5960a326750d5838078e36cf38b85af677262` | `v4.4.0` |
   | `actions/setup-python` | `v5` | `a26af69be951a213d495a4c3e4e4022e16d87065` | `v5.6.0` |
   | `actions/setup-node` | `v4` | `49933ea5288caeca8642d1e84afbd3f7d6820020` | `v4.4.0` |
   | `railwayapp/config` | `v1` | `71a26b7e0f7abd0a2c5700007f2dfe2722c1fb4e` | `v1.3.0` |

   `railway-config.yml` stays off: it still runs only when the repository variable
   `RAILWAY_IAC_ENABLED` is "true", and no variable or secret was set (FR-A2).
4. **Base images pinned by digest**, the multi-architecture index digest, so one pin
   serves CI (amd64) and the laptop (arm64):
   - `Dockerfile`: `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
     (Python 3.12.16 on Debian trixie). Its arm64 layers are exactly the first four layers
     of the local `shortfall:dev` and `shortfall:demo` images, so it is the base those
     were built from; the rebuild of `shortfall:dev` was fully cached.
   - `docker-compose.yml` and the CI `demo` job's service:
     `postgres:18@sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328`,
     the same image the local `postgres:18` already is.
5. **`.github/dependabot.yml`**: weekly (Monday) update pull requests for pip
   (`/requirements`), npm (`/`), GitHub Actions, the `Dockerfile` and `docker-compose.yml`,
   at most 2 open per ecosystem. Python stays on 3.12, Postgres on 18 and `railway` on
   3.20.x: for those only patch versions and new digests are proposed.

## Update pull requests: the rules

- **Dependabot pull requests are never auto-merged**, whatever CI says. Each is reviewed
  like any other change (the auto-merge rule for agent pull requests does not cover them).
- **During the Stage A freeze (through 2026-12-22) none that touches an ml dependency
  (`requirements/`, `ml/`) is merged.** They wait until the freeze ends. A version move
  that changes any gate digit goes in its own pull request with the re-measured numbers
  (`infra-lock-file.md`, "How to regenerate").
- A Python base-image digest also moves pip and the Python patch release, so treat it as
  an ml dependency during the freeze.
- Dependabot may not regenerate the uv-compiled `.lock` files correctly. If a pip pull
  request does not update both locks to match, `ml/tests/test_lock.py` fails in CI. Rerun
  `scripts/lock.sh` on its branch, or close it and move the version by hand.

## How to update a pin by hand

```bash
# npm: edit the version in package.json, then
npm install --package-lock-only --ignore-scripts
npm ci --ignore-scripts && npm run typecheck
#   (no Node here? docker run --rm -v "$PWD":/w -w /w node:22-slim sh -c '...')

# An action: the commit a tag points at (annotated tags are dereferenced to the commit)
gh api repos/actions/checkout/commits/v4.4.0 --jq .sha
#   then `uses: actions/checkout@<sha> # v4.4.0`

# A base image: the multi-arch index digest (the "Digest:" line)
docker buildx imagetools inspect python:3.12-slim
#   then `FROM python:3.12-slim@sha256:<digest>`; tag and digest both stay in the line
```

Then rebuild and test: `docker compose build test && docker compose run --rm test python
-m pytest ml/tests services/demo/tests -q -p no:cacheprovider`, and `docker build --target
runtime .` for the image Railway builds.

## Results

- `npm ci --ignore-scripts && npm run typecheck` in `node:22-slim`: passes.
- `docker compose build test`: every layer cached (the pinned base is the one already in
  use). `ml/tests` and `services/demo/tests` in the `test` container: 278 passed.
- `docker build --target runtime`: builds; `shortfall-demo --help` runs; both packages
  import; Python 3.12.16.

## Not pinned

- **What a pinned action fetches itself.** `railwayapp/config` (composite) uses
  `actions/setup-node@v4`, `oven-sh/setup-bun@v2`, `actions/upload-artifact@v4` and
  `actions/github-script@v7` by tag, installs `@railway/cli` with `npm install -g` at its
  `cli-version` input, and runs `npm ci` without `--ignore-scripts`. Pinning its commit
  fixes which of these it asks for, not their content. The workflow is off; before
  `RAILWAY_IAC_ENABLED` is set (FR-A2), consider replacing it with pinned steps of our own
  or setting `cli-version` to an exact version.
- **The runner image** (`ubuntu-latest`) and the Node version `setup-node` downloads
  (`"22"`) move with GitHub. Pinning them is not part of FR-A3.
- **Dependabot and the CI service image.** Dependabot's actions updater may not move the
  `postgres` digest under `services:` in `ci.yml`; when the compose pull request moves
  it, move the CI one to the same digest.
