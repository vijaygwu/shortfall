# Plan: fraud and risk across all stages

Date: 2026-12-08 · Status: draft

Nothing real can be stolen from Shortfall: every customer, balance and dollar is generated
([decision 0003](../decisions/0003-synthetic-users-only.md)). Two jobs remain. Keep the
deployed system, its secrets and its build from being taken over or abused, and keep real
data out. Then build the fraud controls and models, and measure them on attacks injected
into synthetic data. A catch rate on injected attacks shows the machinery works on attacks
we wrote. **Real-world performance is untested, and with no real users it stays untested.**

- **Ids.** Parts of this file start with `FR-`. Bare ids (G1–G8, M1–M4, U1–U17, C1–C2,
  R1–R8, O1–O8) are requirements in [requirements-risk-ml.md](requirements-risk-ml.md).
  `ML-` and `CO-` ids are parts of [cross-ml-platform.md](cross-ml-platform.md) and
  [cross-compliance.md](cross-compliance.md). The Stage B plan writes "threat B3" for
  FR-B3. An id keeps its number once a stage plan cites it. The Stage C and Stage D plans
  number their injected attacks F1–F7 and F8–F17. The "Injected as" columns below map
  them to threats.
- **Owners.** *You* is the founder, *me* is the assistant leading the build, *agent* is a
  coding sub-agent.
- **Numbers.** "Proposed" marks a number for you to confirm. "Estimate" marks a guess.
- **Today** means `main` at commit `db47bf4` (2026-12-08). Stage plans set their own rule
  values, and this file points to them. Where it quotes one, the value is marked "as read":
  it was compared on that date, and the stage plan wins where the two differ. The same
  holds for section, step and decision numbers.

## Goal

Every threat listed for a stage has a working control before that stage opens, and every
fraud control is measured on injected attacks.

It worked if, at each gate review, there are **0 threats without a live control**, and each
attack persona (G3) has a catch rate and a false-decline rate measured on held-out seeds
with at least 400 episodes (ML-S18).

**Who reviews, and when.** A security review checks every row of a stage's table against
the code, the settings and the injected tests. Its result goes into the stage's review
record.

| Gate | Who runs it | Against | When | Who reads it |
|---|---|---|---|---|
| Stage A | Me (Stage A plan, section 9) | The Stage A table and the rules table below | 2026-12-21, the day before the review (step 5) | You, at the review on 2026-12-22 |
| Stage B | An agent that built none of sign-in, ingest or deploy; me fixes what it finds (Stage B plan, section 9) | That section and the Stage B table | Its security-review step (its step 36) | You, before the candidate freeze (its day 77) |
| Stage C | An agent that built none of the controls, then me (Stage C plan, section 9) | Its section 9 and the Stage C table | Its security-review step (its step 27a), before the candidate is tagged | You sign the report before the candidate is tagged |
| Stage D | An agent that wrote none of Stage D's code, then me (Stage D plan, section 9) | That section and the Stage D table | Its launch check (its step 46) | You, before you approve the tag |

In Stages B, C and D an agent that wrote none of the code under review reruns the injected
tests first; each stage plan names it. Stage A has no injected test to rerun. An outside
penetration test is decision 10.

## Gates: what turns each part on

| Stage | Gate that turns it on ([README.md](README.md)) | Parts turned on |
|---|---|---|
| A: synthetic pilot, weekly forecasts on held-out synthetic personas | None. Kill/continue review on 2026-12-22 | The repo rules; FR-A1 to FR-A11 |
| B: app with synthetic linked accounts | A's synthetic gates: at least 60% of shortfalls caught 7 days ahead, at most 1 false alarm per user per month | FR-B1 to FR-B16 |
| C: simulated small cash advances | B's synthetic gates and 1,000+ synthetic user-months | FR-C1 to FR-C8; three attack personas |
| D: account and debit card, mock-first (vendor sandboxes at most) | C: simulated advance economics work | FR-D1 to FR-D9; card-testing bursts; hot-path controls (R3–R6) |

No part is built before its gate passes. A part that is on stays on in every later stage.

## Scope

- **In:** threats to the deployed system and its build; the data-handling rules the repo
  enforces; attack personas and the controls that answer them; the replay tests for the
  hot-path controls R3 to R6; how fraud controls are measured.
- **Out (explicitly):**
  - Real fraud losses, real identity checks and real chargebacks: there are no real users.
  - How attacks, late labels and reviewers are simulated:
    [cross-ml-platform.md](cross-ml-platform.md), ML-S7 to ML-S12.
  - The hot-path design: the latency budget (R1), the action policy (R2), the rungs of the
    fallback ladder, exploration (R7) and the load test (R8). The Stage D plan owns them
    (its 7.2), with platform parts ML-D1 to ML-D6.
  - Rule values for Stages C and D: the Stage C plan's section 9 and the Stage D plan's
    appendix (A1).
  - Labelling and the no-real-data rule as duties: [cross-compliance.md](cross-compliance.md).
  - A penetration test by an outside firm: not planned; a decision below.

## What is at risk when everything is fake

| Asset | What an attacker gains | Worst case |
|---|---|---|
| Deploy access: the Railway token, write access to the repo | Control of what runs at our address | Our demo with its banner removed, collecting real people's bank logins. This is the one way a fake bank hurts real people |
| Paid keys: the LLM key from Stage B, the hosting account | Our money | A bill run up overnight |
| Sandbox keys, if any are used | Our sandbox quota | The vendor closes our sandbox for breaking its terms |
| The demo password and session secret | A look at made-up data | Nothing real is exposed. The demo can be wiped and reseeded at any time |
| Build inputs: pip and npm packages, GitHub Actions, base images | Code running in CI and in the deployed container | The same as the first row |
| Gate numbers | A stage passes a gate it should fail | You decide on a false number |
| The no-real-data rule | Nothing: this is accident, not attack | A real export or a typed detail ends up in a system that promises it holds none |
| A viewer's trust | A copy of the demo passed off as a real bank | Harm to other people, under our name |

## Rules the repo enforces today

As on `main` at `db47bf4`.

| Rule | Enforced by | Limit |
|---|---|---|
| Nothing under `data/`, and no `.csv`, `.parquet`, `.xlsx`, `.ofx` or `.qfx`, is committed | `.gitignore`; `scripts/check_no_data.py` as a pre-commit hook and in CI on every tracked file | The hook runs only where `pre-commit install` was run. CI runs after the push, so a bad commit is already in history |
| No account-like or card-like numbers in commits | The guard blocks digit runs of 13–19 | It misses numbers split by spaces or dashes and anything shorter than 13 digits. Test card numbers trip it too, which is intended |
| No secrets in commits | The guard blocks private keys, aggregator-style access tokens and any line that assigns a value to `PLAID_SECRET`. `.gitignore` excludes `.env`, `.env.*`, `*.pem`, `*.key` and `secrets/` | It knows 3 patterns. A hosting token, an LLM key or another vendor's key would pass |
| Notebooks are committed without outputs | The `nbstripout` hook and a CI check | None known |
| Every change is sent to an owner for review | `.github/CODEOWNERS`: one owner for every path | CODEOWNERS only requests a review. Whether `main` is protected cannot be seen from the repo. There is no second reviewer |
| Raw card numbers never enter the repo or our systems (decision 0001, rule 1) | Policy, and the digit rule above | No card code exists yet |
| Demo secrets never enter git | `.railway/railway.ts` marks them `preserve()`; they are set once in Railway | Anyone who can read Railway's variables can read them |
| On Railway the demo refuses to start with a missing or default password or session secret, or a session secret under 32 characters | `settings.check_deploy_secrets`; `test_settings.py` | Checked only when Railway's environment variable is present. No minimum length for the password |
| Every demo page needs the shared password, compared in constant time. Public: login, health and `/static/` | `web/app.py` | One password for everyone: no one viewer can be cut off |
| Failed logins: 5 per client address per 300 seconds | `LoginLimiter`, in memory | Per process, and reset by a redeploy. Behind Railway's proxy every visitor can share one address, so 5 wrong tries lock everyone out for 5 minutes. The app does not trust `X-Forwarded-For` (README) |
| Browser hardening: a content security policy starting from `default-src 'none'` with `form-action 'self'`, no framing, no content sniffing, no referrer, no caching of pages. Session cookie for 12 hours, `SameSite=Lax`, HTTPS-only on Railway. API docs pages off. Redirects only to same-site paths | `web/app.py`; `test_security_headers`, `test_open_redirect_blocked` | No form token. The two forms are login and logout. `/logout` also answers GET, so a link can log a viewer out. Harmless |
| Text from the database is escaped on every page | Jinja autoescape; `test_customer_page` checks that stored markup is shown as text. The chart is the one output marked safe, and `chart.py` escapes what goes into it (`test_chart_empty_and_escaping`) | Nothing stops a later template from marking a variable safe |
| Search engines are asked not to index | A `noindex, nofollow` tag in `base.html` | A request, not a control |
| Containers run as a non-root user; data is never copied into an image; local ports bind to 127.0.0.1; the `app` and `test` containers have no network | `Dockerfile`, `.dockerignore`, `docker-compose.yml` | The local database password is a committed development default, used locally only |
| CI can only read the repo. The Railway workflow is off until a repository variable turns it on, and runs only for pull requests from this repository | `ci.yml`, `railway-config.yml` | That workflow asks for write access to pull requests and an identity token, and passes the Railway token to `railwayapp/config`, pinned by commit (FR-A3), which itself pulls its inner actions by tag and the Railway CLI by version (infra-pin-rest.md, "Not pinned"). Once on, its plan job runs on every pull request from this repository that touches `.railway/**`, before your review; its apply job runs on merge |
| Every input is pinned (FR-A3): pip and npm lock files with hashes (`requirements/*.lock`, `package-lock.json`), installed with `--require-hashes` and `npm ci --ignore-scripts`; actions by commit; base images by digest; Dependabot opens weekly update pull requests, never auto-merged | `requirements/`, `package-lock.json`, `ci.yml`, `Dockerfile`, `docker-compose.yml`, `.github/dependabot.yml`; `ml/tests/test_lock.py` | What a pinned action pulls in itself is not pinned (infra-pin-rest.md, "Not pinned"). A pin is only as good as the review of the pull request that moves it |

## Attack personas

The four agreed personas (G3). The generator injects them and labels every attacker event
in the truth tables (ML-S8, ML-S14).

| Persona (G3) | What is injected | First stage | Controls that answer it | Threat rows |
|---|---|---|---|---|
| Card-testing burst | 15–20 authorization attempts in about 2 seconds | D | Burst velocity counters on the hot path, de-duplicated on the network trace id (R3); step-up or decline by the policy (R2) | FR-D1 |
| Account takeover soon after payday | A new device or a password reset on an honest user's account soon after pay lands, then an advance request, card spending or a transfer out | C for advances; D for cards and transfers | The disbursement guardrail blocks after a recent device or password reset, a returned payment or a dispute (U7); a hold after a change of payout details; step-up on risky actions | FR-C2, FR-D4 |
| Fake payroll | Deposits dressed as payroll that unlock an advance, which is cashed out at once | C | Payroll checks before any limit: payment type, originator, amount pattern, employer-cohort repayment (U5), on the generator's payroll detail (G8) | FR-C5, FR-D5 |
| Fraud ring | Users who share devices and accounts, opening and borrowing together | C; D | Velocity rules per device and account; graph features across devices, payees and IP addresses (memo) | FR-C3, FR-D3 |

Rules for every persona:

1. **Rarity is a setting.** Fraud defaults to 0.1–0.5% of authorizations (G4). The Stage C
   and Stage D plans set their own attacker shares to reach the counts in rule 4 (their
   7.1). All of them are assumptions.
2. **Outcomes arrive late** (G5). Chargebacks take 15–45 days. Faster stand-in signals come
   first: failed verification, card freeze, dispute, returned payment, network fraud alert.
3. **An attack must work with controls off.** Each persona gets paid in at least 90% of
   attempts when every control is disabled (an acceptance check in the Stage C and Stage D
   plans). Otherwise catching it proves nothing.
4. **Counts.** At least 400 episodes per persona behind any catch rate (ML-S18). The Stage D
   plan pools its held-out populations to reach them.
5. **A sealed pack.** An agent that writes no rules or model code writes more attacks. They
   are opened once, at the review (ML-S15, level 6).
6. **More kinds.** The Stage C plan adds its own: a made-up identity, never-pay, a ladder
   climber and dispute abuse (FR-C1, FR-C4, FR-C6). The Stage D plan adds six: stolen card
   details used with no test burst, mule accounts, scam payments, false disputes, funding
   fraud and early-pay pullback (FR-D1 to FR-D6, FR-D9). Scam payments and mule accounts
   are not among the agreed personas; adding them is a decision (decision 9).
7. **Attacks just under each rule** (proposed; decision 11). A rule with a number invites
   an attacker who stays one step inside it. Every such rule gets a variant that does so
   (table below). The open sets hold them, so a model can learn what a rule cannot see. One
   per rule also goes into the stage's sealed pack. A rule cannot stop its own variant, so
   two things are read: the dollars one episode takes, against the hard caps; and the
   stage's catch line with and without the variants.

| Rule (value as read on 2026-12-08) | Stage | Variant just under it |
|---|---|---|
| Step-up or decline from the 5th authorization inside 10 seconds | D | 4 authorizations in 10 seconds, again and again |
| 20 card payments per card per hour | D | 19 in an hour |
| $1,000 of card spend per day | D | $999 in a day |
| A warning and a hold on a first payment over $100 to a new payee | D | A first payment of $99, then more to the same payee |
| 3 new payees a day | D | 3 new payees every day |
| A one-time code for a transfer over $250 | D | Transfers of $249 |
| No money out for 24 hours after a change of password, device or contact details | C, D | A request 24 hours and 1 minute after the change |
| Pulled-in money held for 3 days | D | Money moved out on day 4, before the return arrives |
| Review at 3 disputes in 90 days | D | 2 disputes in every 90 days |
| Linked groups of 3 or more go to review | D | A ring split into pairs |
| 3 opt-ins per IP address per day | C | 3 a day from each of many addresses |
| 1 advance request per user per day | C | One request every day, each at the cap |

## Stage A

**Synthetic pilot: weekly forecasts on held-out synthetic personas. No gate to start. The
kill/continue review is on 2026-12-22.** The system is a Python package, CI and the demo on
Railway. The threats are to the deployed demo, its secrets and its build.

| # | Threat | Control today | Simplest next step | Upgrade when | Owner | By when |
|---|---|---|---|---|---|---|
| FR-A1 | A secret reaches git, a log or CI | The guard's 3 patterns; `.gitignore`; `preserve()` in the Railway config | Turn on the code host's secret scanning and push protection, if the plan offers them (open). Add a guard pattern for each new key format on the day the key is created. From Stage B, secrets live only in the host's secret store, never in logs. CI holds no paid key. It holds one deploy key, the repository secret `RAILWAY_TOKEN`, and only while the Railway workflow is on (FR-A2) | A secret is found in history: rotate it within 1 hour; rotation, not history rewriting, is the fix. A key format the guard cannot match: a general secret scanner in CI | You: the settings. Agent: each pattern | Settings: 2026-12-22. A pattern: the day its key is created |
| FR-A2 | Deploy access is stolen and the demo is replaced | The Railway workflow is off; no token is in the repo | Step 2: a project token scoped to this one project, stored only as a repository secret. No agent ever holds it. Two-factor sign-in on your GitHub and Railway accounts. `railway-config.yml` reads that secret only while the repository variable `RAILWAY_IAC_ENABLED` is "true". Its plan job then runs on a pull request before your review, and a branch of this repository that edits a workflow can read a repository secret before review too. So the secret is stored, and the variable set, only after FR-A3's pins are merged and the workflow runs only after merge, behind your approval (decision 2, decided) | A second person or service needs to deploy: one token each | You | Two-factor: confirmed 2026-12-10. The token: before the workflow is turned on |
| FR-A3 | A poisoned dependency, action or base image | **Built** (step 1, pending review). Python (`infra/lock-file`, 2026-12-10; infra-lock-file.md): `requirements/dev.lock` and `runtime.lock`, with hashes, installed with `--require-hashes` by the laptop venv, CI and both Docker images; `ml/tests/test_lock.py` fails when they and the `pyproject.toml` files disagree. The rest (`infra/pin-rest`, 2026-12-10; infra-pin-rest.md): `package-lock.json` with integrity hashes, installed by `npm ci --ignore-scripts`; every action pinned by commit SHA; `python:3.12-slim` and `postgres:18` pinned by digest; `.github/dependabot.yml` for pip, npm, actions and images, weekly, never auto-merged, and no ml dependency merged during the freeze | Step 1: lock files with hashes for pip and npm, actions pinned by commit, base images pinned by digest, automated update pull requests | Before any paid key or deploy token can be reached from CI | Agent | 2026-12-19, the Stage A freeze |
| FR-A4 | The demo password is guessed or passed on | The login limiter; the start-up check on secrets | Step 3: start-up refuses a password under 16 characters. You set a random one and change it after each showing (proposed) | More than about 10 viewers at once, or one viewer must be cut off: per-viewer access (FR-B3) | Agent: the check. You: the password | Before the demo's deploy step |
| FR-A5 | Public endpoints are abused: `/login`, `/healthz` and `/static/` answer anyone, and `/healthz` queries the database on each call | The login limiter | Step 4: a spend limit on the hosting account and a rate limit at the host's edge, if the host offers them (open). Otherwise a small in-process limit on `/healthz` | Logs show over 1,000 requests an hour from people not logged in (proposed) | Me reads the host's documents; agent builds the fallback | Before the demo's deploy step |
| FR-A6 | The demo is taken for a real bank, or copied and passed off as one | The banner and footer on every page; the no-index tag; the password | The banner test on every route (CO-A1; cross-compliance.md, step 1). No page is public except login, health and `/static/` | A public page is added: it carries the banner and is covered by the test | Agent | Before any link is shared, and no later than 2026-12-22 |
| FR-A7 | Real data gets in by accident: a real export is imported, or a dataset about people is downloaded "for realism" | The data guard; the importer runs only on a laptop | CO-A4 and CO-A5. The README section that explains how to import a real export is removed (CO-A3). The Stage A plan proposes a check in code: no dataset id, no import and no forecast (its forecast-record step and decision 12) | Stage B has a database: users without a dataset id are counted daily (CO-B6) | Me: the README. Agent: the check | 2026-12-22, in the Stage A plan's docs and forecast-record steps |
| FR-A8 | An agent does damage: agents write most of the code | Owner review; CI can only read the repo | Agents work on branches and open pull requests. They hold no deploy token and no vendor key, accept no vendor terms, and treat fetched pages as data, not instructions. `main` requires your review and passing CI (you confirm the setting) | An agent must deploy: a preview environment with its own throwaway token | You confirm; me keeps the rule | 2026-12-10 (decision 1) |
| FR-A9 | A gate number is wrong or has been altered | Data regenerates from a seed; CI reruns the Stage A notebook | Dataset ids on every result. Gate seeds are picked by the reviewer after the code is tagged, and each is used once (ML-S13, ML-S15). A CI job recomputes the headline numbers and fails on an unexplained change | The registry starts (ML-B4) | Agent | 2026-12-19, in the Stage A plan's gate-report, dataset-id and gate-command steps (its steps 1a, 1b and 11) |
| FR-A10 | Markup in generated text runs in a viewer's browser: a merchant name, a message or, from Stage B, LLM text that holds HTML | Every page escapes database text; the policy lets no script run; two tests (rules table) | None needed for the demo | Stage B: LLM text and API fields are shown escaped, never as HTML. A test puts markup into a merchant name and an LLM output. A second test fails on any variable marked safe, outside an allow-list of one: the chart | Agent | Holds today. The markup test: the Stage B plan's explain step (its step 31). The marked-safe test: its web-app step (its step 18) |
| FR-A11 | A forged form post: another site makes a signed-in viewer's browser send a request | `SameSite=Lax` on the session cookie; `form-action 'self'`. The only forms are login and logout, and nothing a viewer does changes data | Accept it for the demo (decision 13) | Stage B has forms that change state (link, unlink, delete, plan): a form token or a same-origin check on each. The Stage B plan's test "Forged form posts are refused" (its threat B3) covers it | Agent | Accepted today. The token: the Stage B plan's sign-in step |

**Steps for FR-A2 to FR-A5.** The Stage A plan leaves the demo's threats to this file, so
they are steps here. Each is one branch and one PR unless marked. Sizes: S is up to half a
day, M up to 2 days.

| # | Step | Owner | Size | Depends on | By when |
|---|---|---|---|---|---|
| 1 | `infra/pin-and-lock` (FR-A3), **built** in two branches, pending review: a lock file with hashes for `ml` and for `services/demo` (`infra/lock-file`, infra-lock-file.md); an npm lock file for `.railway`, actions pinned by commit, base images pinned by digest and a Dependabot config for update pull requests (`infra/pin-rest`, infra-pin-rest.md) | agent | M | — | 2026-12-19. Gate numbers need pinned versions (cross-ml-platform.md, "Reproducibility") |
| 2 | Deploy token (FR-A2). Not a branch: you create a Railway project token scoped to this one project, store it only as the repository secret `RAILWAY_TOKEN`, and confirm two-factor sign-in on both accounts | you | S | The host's vendor page (cross-compliance.md, step 3) | Before the variable `RAILWAY_IAC_ENABLED` is set to "true" |
| 3 | `demo/password-length` (FR-A4): `check_deploy_secrets` refuses a `DEMO_PASSWORD` under 16 characters, with a test. You then set a random one | agent; you | S | — | Before the demo's deploy step (demo plan, step 10) |
| 4 | `demo/healthz-limit` (FR-A5): me reads the host's documents for a hard spend limit and an edge rate limit, into the host's vendor page. If either is missing: an in-process limit on `/healthz` and a database check cached for a few seconds | me; agent | S | The host's vendor page | Before the demo's deploy step |
| 5 | Security review (every Stage A row). Not a branch: me checks each row against the code and the settings, and writes the result into the Stage A review record | me | S | Step 1; steps 2 to 4 where their trigger has happened | 2026-12-21 |

Step 1 adds one pull request to your reviews before the freeze, beside the 15 the Stage A
plan counts (its decision 9). Steps 3 and 4 add up to two before the demo is deployed.

**What the 2026-12-22 review checks.** The goal can fail in three ways:

| Due | Rows | The goal fails if |
|---|---|---|
| By the review, whatever happens | FR-A1's two settings (or a note that the plan does not offer them), FR-A3, FR-A7, FR-A8, FR-A9 and FR-A6's banner test | Any of them is open on 2026-12-22 |
| Before a trigger that may not have happened yet | FR-A2: the Railway workflow is turned on. FR-A4 and FR-A5: the demo is deployed or a link is shared | The trigger happened without its control |
| Holding today | FR-A10, FR-A11 | Step 5 finds either one broken |

**If the demo is compromised** (proposed; target: offline within 1 hour of noticing):

1. Take it offline: remove the public domain or stop the `web` service.
2. Rotate `DEMO_PASSWORD`, `SESSION_SECRET` (this logs everyone out), the Railway token and
   every vendor key.
3. Wipe and reseed: `shortfall-demo seed --reset`.
4. Find the cause. If a rule changes, record it in `docs/decisions/`.

There is no one to notify, because no real person's data exists. The one exception is real
data found in the system (FR-A7): delete it, find how it got in, and tell you the same day.

## Stage B

**App with synthetic linked accounts. Turned on when Stage A passes its synthetic gates: at
least 60% of shortfalls caught 7 days ahead and at most 1 false alarm per user per month.**
New here: an API, a database of generated users, our own synthetic aggregator (a vendor
sandbox at most, for a contract test), webhooks, per-user sign-in and an LLM key. The memo's
controls for this stage (token hygiene, encryption, account-takeover protection) are
practised on tokens and accounts that guard nothing real. Fraud rules and attack personas
start in Stage C. The Stage B plan (section 9) gives each row below an injected test and
needs 100% of them blocked at its gate.

| # | Threat | Control | Simplest version that works | Upgrade when |
|---|---|---|---|---|
| FR-B1 | An aggregator token is stolen (the synthetic aggregator's, or a sandbox's) | Token hygiene | Tokens are encrypted in the database with a key held in the host's secret store. They are never logged, never sent to the browser, and revoked on disconnect or delete. A sandbox key, if one exists, rotates every 90 days (proposed) | A token is found in a log: rotate it, then add its pattern to the guard |
| FR-B2 | The database or a backup leaks, or is changed | Encryption and least access | Encrypted connections. One database role per service; the truth tables sit in their own schema, which the pipeline's role cannot read (ML-S14). Backups hold only generated data, and one restore is tested. What the host encrypts on disk is an open question | A row without a dataset id appears (CO-B6): the app goes offline until it is explained. The step is `stage-b/provenance-stop` (cross-compliance.md, step 6; the Stage B plan's step 21) |
| FR-B3 | Account takeover: someone signs in as a synthetic customer, a viewer or the owner | Sign-in protection | Per-user sign-in replaces the demo's shared password. The Stage B plan builds a small one in `services/api`; buying a hosted one instead is its decision 5. Failed tries are limited per account and per address and held in the database, which ends the shared lockout. Sessions expire. Linking, unlinking and deleting need a fresh sign-in. The owner has a second factor. A scripted test: 10,000 guessed sign-ins across 300 accounts open 0 | Stage C: a takeover can now take a simulated advance (FR-C2) |
| FR-B4 | A forged webhook pushes fake transactions | Verify every webhook | Check the signature and the timestamp; drop replays and anything older than 5 minutes (proposed). Treat a webhook as a hint and fetch the data again. A test sends unsigned, wrongly signed, replayed and stale webhooks: 0 rows are written | A provider cannot sign: poll instead |
| FR-B5 | A secret leaks through code, logs or CI | Folded into FR-A1 | FR-A1 carries it into every stage: the host's secret store, nothing in logs, a guard pattern per key format, no paid key in CI, and no deploy key there except FR-A2's while the Railway workflow is on | As FR-A1 |
| FR-B6 | Text inside a transaction steers the LLM | The LLM gets data, not instructions, and cannot act | No tools. One customer's computed facts at a time, with merchant names as data fields. The figure check blocks any number the LLM was not given (ML-B8). A test: 20 instruction-like merchant names change 0 figures | The LLM is given a tool or a new kind of input: this row is reviewed first |
| FR-B7 | More reaches the LLM provider than needed | Send the minimum | Computed values and merchant names only: no customer names, account ids, tokens or raw descriptions (CO-B4). All of it is generated; the habit is what is practised | Raw descriptions are wanted for merchant clean-up: person-to-person lines are removed first |
| FR-B8 | Data lands in logs and error reports | Log ids, not content | No descriptions, balances, tokens or sign-in codes in logs. A CI scan of a test run's logs for the guard's token and digit patterns finds 0 | None planned |
| FR-B9 | Stolen cards pay for plans | No payments exist | The plan is a mock with no card form and no payment provider (Stage B plan). The form test in CO-B7 fails on any card field | Never: decision 0003 rules out real payments |
| FR-B10 | Something leaks anyway | A written plan | One page: rotate keys, revoke every token, take the app offline, reseed. There is nobody to notify, unless real data was found (FR-A7). One table-top run before the Stage B review | Stage C: add how to stop simulated advances |
| FR-B11 | One signed-in user reads another's data | Every query is tied to the signed-in user | A test asks every route for another customer's data: all answer "not found". Viewers are read-only and every view is logged | None planned |
| FR-B12 | Someone enters real data | No way in | Sign-up is closed. No contact or card field exists. The link page lists only made-up banks. Start-up refuses a production aggregator host or key (CO-B5, CO-B7) | A form field is added: the test in CO-B7 must list it |
| FR-B13 | The LLM key is abused, or the bill is run up | Budgets | The key stays on the server. Calls come only from the job that writes messages, never from a public request. A daily call cap in code, and a monthly ceiling at the provider if it offers one (open). The numbers are below. When a cap trips, templates take over | Calls from a request path are wanted: per-session limits first |
| FR-B14 | The simulator's controls are reached from outside | Keep them private | Its admin routes need a service key and are not on the public network (Stage B plan) | None planned |
| FR-B15 | The public API is abused | Limits on every route | Every route needs a signed-in session except four: sign-in, health, the signed webhook receiver, and sign-up with the simulator's token. Rate limits per session and per address. Page sizes are capped. The numbers are below | Traffic passes the FR-A5 line |
| FR-B16 | A one-time sign-in code is read from the outbox | Keep the code unreadable | Codes are stored hashed (`login_codes`, Stage B plan). The one readable copy is an outbox row that only the simulator's service role reads, over its keyed internal route (FR-B14). It is erased when read, or after 10 minutes. No page or log shows a code (FR-B8). A test: across every route, a viewer or another customer reads 0 codes | Codes are ever sent outside the system: not planned, because nothing is sent out (CO-B8) |

FR-A10 and FR-A11 grow here: LLM text is shown escaped, and every form that changes state
carries a token (their "Upgrade when" cells).

**FR-B15 and FR-B13: the numbers** (proposed). The Stage B plan takes them from here (its
threats B13 and B15, and its decision 5). Its sign-in and explain steps build them, and its
decision 8 sets the monthly ceiling.

| Limit | Value (proposed) | Why this size |
|---|---|---|
| Requests per session | 60 a minute | A person taps far less; a script that copies pages does not |
| Requests per address | 600 a minute. Calls that carry the simulator's token get their own allowance, sized after the first scripted run | Scripted customers all come from one address |
| Failed sign-ins | 5 per 300 seconds, per account and per address (Stage B plan, threat B3, as read) | The demo's limiter, now per account |
| Rows per page | 100 at most | No route returns a whole table. The demo's customer page shows 25 |
| LLM calls a day from the message job | 1,000 | Estimate: weekly summaries for 450 live customers on one day, with one retry each, are 900 |
| LLM calls a day from suite runs | 1,000, counted apart | Estimate: one 600-call suite run with retries. No step runs a separate audit, so none is budgeted (decision 12) |
| LLM calls a month | 8,000 | Estimate: 2,300 messages with one retry each (4,600) and five suite runs (3,000) are 7,600 |

## Stage C

**Simulated small cash advances. Turned on when Stage B passes its synthetic gates and
1,000+ synthetic user-months have run through the app.** Mock money moves for the first
time. The memo's plan stands in simulated form: identity, device and fraud scoring come from
outside the model (here a mock, or a sandbox at most), and advances start with rule-based
velocity checks. The Stage C plan builds two products, overdraft cover and an earned-wage
advance (U1); "advance" below means either. Both limits start at that plan's low cap (the
memo's starting cap was $25–100), which bounds what one attacker takes on a first payout.

The Stage C plan ([stage-c-micro-advances.md](stage-c-micro-advances.md), section 9) injects
an attack for each row, numbered F1 to F7, and sets the targets.

| # | Threat | Injected as | Control | Simplest version that works | Upgrade when |
|---|---|---|---|---|---|
| FR-C1 | A made-up identity takes an advance | Stage C plan, F1 | An identity check before the first advance | A simulated identity provider with a stated accuracy. A failed or unclear result means no advance | A sandbox adapter is added (Stage C plan, decision 6) |
| FR-C2 | Account takeover: the attacker asks for an advance | G3, takeover soon after payday (Stage C plan, F5) | A check before money moves | The disbursement guardrail (U7): under 50 ms, it reads the precomputed entitlement and blocks after a recent device or password reset, a returned payment or a dispute. Payout only to the account that was underwritten. A 24-hour hold after a change of password, email, phone or device (proposed), and a one-time code | Takeovers get through in the injected runs |
| FR-C3 | One person or a ring opens many accounts | G3, fraud ring (Stage C plan, F4) | Device signals and velocity rules | The rules in the table below | Rings get past the rules: shared-device and shared-account counts become model features |
| FR-C4 | Never-pay: takes the advance and leaves | Stage C plan, F2 and F3 | A low cap; limits rise only after repayment (memo; U3) | Both limits start at the Stage C plan's low cap. One open advance and one open cover episode at a time. Nothing new while a repayment is overdue | Nothing stops these before the first payout; caps bound them. The Stage C plan reports the fraud share at which the economics turn negative |
| FR-C5 | Inflated income: fake payroll, or money moved in circles | G3, fake payroll; Stage C plan, F6 | Payroll checks before any limit (U5) | Payment type, originator, amount pattern and employer-cohort repayment, on the generator's payroll detail (G8). Transfers between a user's own accounts are not income. The limit counts recurring pay only | Fake payroll passes: add features for money that arrives and leaves within days |
| FR-C6 | A repayment is disputed as not agreed to | Stage C plan, F7 | A record of consent | The user's agreement to repay (time, screen version, amount, date) is stored in the decision record (CO-C7). No second advance after a dispute | Dispute volume needs the Stage D process |
| FR-C7 | A bug or a careless change raises limits or sends mock money without bound | Fault injection | Hard caps in code | A per-user cap and a cap on money out per day that code cannot exceed (the Stage C plan sets both). Cap changes need your review. Idempotency keys stop double payouts | A second reviewer exists: two approvals for a cap change |
| FR-C8 | The identity or fraud provider is down or slow | Fault injection | Fail closed | No new advances until it is back. Repayments run as normal. A test times out every call: 100% of those requests get no advance | None planned |

### Velocity rules

Velocity rules limit how often something may happen. All starting values are proposed, and
they are tuned on tuning seeds only.

| Rule | Starting value (proposed) | Why |
|---|---|---|
| Open at once, per user | 1 advance and 1 cover episode | Limits what one user can owe to the caps |
| Users per device | 1 | Stops one phone opening many accounts |
| Users per linked bank account | 1 | Stops one account backing many identities |
| Accounts per verified identity | 1 | Stops one identity signing up twice |
| Advance requests per user per day | 1 | Stops scripted retries |
| Advance after a change of password, email, phone or device | None for 24 hours | Covers takeover soon after payday |
| Money out per day, all users | Pushes pause when a day's total passes 3 times the average of the last 7 days. The Stage C plan adds a cap in code per applicant per day | Limits the worst day |

The Stage C plan sets the values this file leaves open (its section 9): history before a
first limit, caps in code on what is owed, users per card token, opt-ins per IP address,
the trace-id rule (G2), the settle-first rule, and what a shared-use hit does. They are not
repeated here.

Every rule hit is stored with the decision record (CO-C7). A fraud decline is a decision
too, with reason codes (CO-C2).

### Vendors and mocks

The requirements allow mock services, or vendor sandboxes at most, and never a live account
(section 7).

| Need | Default | What a sandbox would add | Fallback |
|---|---|---|---|
| Identity check | A simulated provider. Its accuracy is a setting in the Stage C plan (7.1) | Socure, Alloy or Sardine in sandbox mode. A sandbox returns set answers for test identities, so it tests our handling of requests, timeouts and errors. It does not test detection | The mock |
| Device signals | Generated device ids, and our own count of users per device | Nothing: there are no real devices | The same |
| Fraud score | None is bought. Rules first, then our own model | The same as for identity | Rules only |

A simulated provider's accuracy is an input. Results are reported at three settings, never
at one.

### Labels

The truth tables know which persona made each attack (ML-S14). The system must still label
losses the way a real one would: **credit** (tried to repay), **first-party fraud** (never
meant to), **third-party fraud** (takeover or a made-up identity) or **unknown**. Labels come
from rules and from the simulated reviewers (ML-S9), with the delays of the label simulator
(G5). An advance not yet due is unknown and is censored, never counted as good (M3).

**How we know it works,** per persona, on held-out seeds and the sealed pack:

- Share of attack episodes stopped before payout.
- Share of honest requests blocked or held.
- Fraud loss per $1,000 disbursed.
- Share of the system's own labels that match the truth.

Each is reported with its count and interval. The targets are the Stage C plan's: the fraud
row of its gate table (section 2). This file sets none. That plan also says its fraud-loss
line is not yet checked against what the caps allow, and confirms or moves it at its
simulator freeze.

## Stage D

**Account and debit card, mock-first, with vendor sandboxes at most. Turned on when Stage
C's simulated advance economics work.** A card-network simulator sends authorizations
(ML-S11). Each one is
approved, stepped up or declined in under 50 ms at p99 (R1): rules first, then features, the
model, and a policy on expected loss (R2). The order of building stays the memo's: rules,
then our own model in shadow, then our model acting.

The Stage D plan ([stage-d-bank-account.md](stage-d-bank-account.md), section 9) numbers the
injected attacks F8 to F17. Its appendix (A1) sets the starting values this file leaves
open: burst sizes, payment counts, amounts, holds and group sizes. The table below does not
repeat them. Persona rule 7 lists them as read on 2026-12-08.

| # | Threat | Injected as | Control | Simplest version that works | Upgrade when |
|---|---|---|---|---|---|
| FR-D1 | Stolen card details are tested and used | G3, card-testing burst (Stage D plan, F8); stolen details used with no burst (F9) | Every authorization is scored as it happens | Rules: block lists, hard caps and burst counters (R3). The user can freeze the card | Our model beats rules alone ("When to build", below) |
| FR-D2 | A scam: the user is tricked into sending money | Not an agreed persona. Stage D plan, F14, if you approve it | Payee checks and a pause | Warn on, and hold, the first payment to a new payee above a set amount. A limit on new payees per day | You add the persona, and a model beats these rules |
| FR-D3 | Mule accounts and rings move money on | G3, fraud ring (Stage D plan, F12); mule accounts (F13, not an agreed persona) | Links between accounts | A daily job links accounts that share a device, a payee or an IP address. Linked groups above a set size go to the review queue (O6). The Stage D plan runs the job more often | The links become graph features of the scorer |
| FR-D4 | Account takeover, with a balance to take | G3, takeover soon after payday (Stage D plan, F10) | A check on risky actions | Step-up verification for a new device, a new payee, viewing card details or a large transfer. For a set time after a change of password, device or contact details: no P2P payment, no transfer out, and step-up on card payments | Takeovers get through in the injected runs |
| FR-D5 | Early direct deposit is paid out, then the deposit is reversed or never arrives | G3, fake payroll (Stage D plan, F11); early-pay pullback (F17) | Treat it as credit | The limit comes from the Stage C model. Only for payers that passed the payroll checks (U5) | Loss curves by origination week (O5) show which payers are safe |
| FR-D6 | False disputes: a user disputes a payment they made | The label simulator (G5); Stage D plan, F15 | Dispute history per user | Count disputes per user; cases above a count go to the review queue | A model beats the count |
| FR-D7 | Our ledger and the bank's records disagree | Fault injection in the mock bank: the Stage D plan's injected breaks | A double-entry, append-only ledger, corrected by reversal (decision 0001, rule 3) | Compare our ledger with the mock or sandbox records every simulated day. A difference stops new money movement on that account until it is explained (proposed). The Stage D plan adds a wider stop for a difference in the pooled account | None planned |
| FR-D8 | The scorer is slow or down while an authorization waits | Fault injection | The fallback ladder (R4) | The hot-path controls below | None planned |
| FR-D9 | Funding fraud: money pulled in from a linked account is later returned as not agreed to | Stage D plan, F16 | A hold on pulled-in money | Pulled-in money cannot leave for a set time, and a new account has a daily pull limit | The Stage D plan's target for returned dollars still held is missed |

### Hot-path controls

The Stage D plan owns the hot-path design (its 7.2): the latency budget (R1), the policy
(R2), the rungs of the ladder, exploration and the load test. This file owns the threat
rows above and the replay tests for R3 to R6 below. Each test replays traffic from the
card-network simulator.

| Control | What it does | What it answers | Test on synthetic data |
|---|---|---|---|
| R3. Burst velocity counters over 10 seconds to 5 minutes, read and incremented atomically on the hot path and de-duplicated on the network trace id. Longer windows are updated asynchronously | Counts attempts per card, device and merchant while a burst is still running | Card-testing bursts (G3). Duplicate retries (G2) must not look like a burst, and must not be counted twice | Three replays. Bursts: step-up or decline by the attempt the Stage D plan's burst rule names (the 5th, as read). A storm of retries with one trace id: no counter moves. Both at once from many threads: counts are exact |
| R4. Fallback ladder: the full model, then a model on the request's own fields, then rules. Rules approve low-dollar card-present transactions and step up high-risk online ones | Keeps deciding when features or the model are late | FR-D8; an attacker who strikes during an outage | Switch off the feature store, then the model. Report action rates and fraud dollars let through at each rung, against the truth (G6) |
| R5. Explicit flags for missing features, and training with whole feature groups masked | A timeout never reads as "low risk" | Silent loss of features | Mask each feature group at serving: the scores of attack traffic must not fall (ML-D3) |
| R6. No retries on the hot path. Deadlines propagate. Circuit breakers recover with jitter. A short-lived local cache holds hot merchant features | Holds the 50 ms p99 when a dependency fails | Retry storms; a stampede when a dependency comes back | The load replay at 1,000 and 10,000 per second (R8) with one dependency slowed: p99 stays under 50 ms. Cached values are no older than the Stage D plan's cache time (60 seconds, as read) |

### In-house models

The memo's design: real-time models for card payments and P2P payments, with graph features
across devices, payees and IP addresses and a gradient-boosted scorer. Serving, masked
training and late labels are in [cross-ml-platform.md](cross-ml-platform.md), ML-D1 to ML-D6.

| Model | Inputs | Method | Baseline it must beat | Measures (M1) | Evaluation | Fails safely by |
|---|---|---|---|---|---|---|
| Authorization scorer | The request (amount, merchant category, card-present or online, device, merchant); velocity counters; the user's history; graph features | Gradient-boosted trees, then a policy on expected loss: probability × amount (R2) | Rules alone on the same events; rules plus a model on the request's own fields | PR-AUC, recall at a fixed false-decline rate, dollar-weighted recall, expected dollar loss, calibration error. Never accuracy or ROC-AUC | Train on earlier simulated weeks, test on later ones. Use only rows whose labels have matured (M3). Leave one persona out of training and test on it. The sealed pack. Then shadow, 1%, 10%, 100% (O7) | The fallback ladder (R4) |
| P2P scorer | The sender's history; the payee's age and pattern of money in; links between sender and payee; amount and timing | Gradient-boosted trees | The FR-D2 rules | The same, with delayed good payments in place of false declines | The same | Rules on timeout |

**When to build.** Rules, counters and the fallback ladder come first. The scorer starts in
shadow once the simulators give 400 episodes per persona. It acts only if it beats both
baselines on gate seeds, by more than the 95% interval:

| Baseline | Compared on | Why these measures |
|---|---|---|
| Rules alone on the same events | Recall at a fixed false-decline rate; dollar-weighted recall; expected dollar loss | Rules give an action, not a probability. PR-AUC and calibration error do not exist for them |
| Rules plus a model on the request's own fields | The same three, and PR-AUC and calibration error | Both sides give a probability |

Gate seeds are picked only after the candidate is frozen (ML-S15). So the check runs twice:
on tuning seeds before release, on every measure above, in the Stage D plan's release
checks (its 7.2, check 1); and on gate seeds at the review, in its kill/continue lines (its
section 2), where line 2 reads dollar-weighted recall and recall against both baselines,
and PR-AUC against the second. Those lines hold the numbers. This file sets none.

### Disputes and chargebacks

All simulated: the label simulator raises disputes and chargebacks with their delays (G5).

1. A dispute arrives. We record the time, the payment and the reason.
2. If the user says it was not them: freeze the card or block the payee. Both are stand-in
   signals for monitoring (O1).
3. A provisional credit, if the Stage D plan gives one, is a ledger entry.
4. The case goes to the review queue (O6). Simulated reviewers decide; they see the evidence
   and not the model score.
5. The outcome is recorded: third-party fraud, scam, false dispute, merchant error or not
   fraud. Ledger entries are reversals, never edits.
6. The outcome becomes a label with its arrival time. Rows younger than the chargeback
   window stay censored (M3).

**How we know it works:** fraud dollars let through per $10,000 moved; false declines per
1,000 good authorizations; share of recorded outcomes that match the truth; ledger
differences still open at the end of a simulated day: $0.00.

## What the fraud numbers can and cannot say

- **They can say:** the pipeline runs end to end; controls fail closed; counters stay exact
  under duplicates; the latency budget holds under replayed load; a model beats rules on the
  attacks we generated, including a persona it never trained on.
- **They cannot say** how any of this does against real attackers. Injected attacks are the
  ones we thought of, and they do not adapt to our controls unless we script it. Persona
  rule 7 scripts the simplest adaptation: staying just under each rule.
- **Rates are inputs:** how rare fraud is, how accurate the simulated identity provider is,
  how good the simulated reviewers are. Results are reported across settings.
- **The fixed sentence** on every fraud result: "Catch rate on attacks we injected into
  synthetic data (dataset `<id>`). Real-world performance is untested."

## Costs

| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Hosting the demo and, later, the app | Not known | Not known | Railway's price is an open question. A spend limit is part of FR-A5 |
| Lock files, pinning, update pull requests | $0 | $0 | Built into pip, npm and the code host. Step 1, an M task for an agent |
| Secret scanning and push protection | Not known | Not known | Depends on the code host's plan and on whether the repo is public |
| Identity and fraud vendors | $0 | $0 | Mocks by default. A sandbox's price is open until its terms are read (CO-C1) |
| Load test at 10,000 authorizations per second | Not known | — | Where it runs is open. The Stage D plan's decision 8 sets a spending ceiling first |
| A penetration test by an outside firm | Not planned | — | Price not known; a decision below |

## Risks and open questions

| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| Real-world fraud performance is untested and stays so | No claim about real attackers can be made | Nothing in this project. Every result carries the fixed sentence | From now |
| Deploy access is stolen and the demo becomes a phishing page | Real people could be harmed by a fake bank | FR-A2: a scoped token, no agent access, two-factor sign-in confirmed by you | Before the Railway workflow is turned on |
| An input not pinned: built for pip, npm, actions and images (step 1; infra-lock-file.md, infra-pin-rest.md). What remains is what a pinned action fetches itself | One bad upstream release runs in CI and in the container. Gate numbers cannot be rebuilt exactly | Step 1 (FR-A3), built; review each update pull request | 2026-12-19 |
| Is `main` protected, and is two-factor sign-in on? | CODEOWNERS alone blocks nothing | Settled 2026-12-10: two-factor on for both accounts; `main` kept by the merge rule (decision 1; the Stage A plan's decision 9) | Settled |
| The guard knows 3 secret patterns | A hosting token or an LLM key could be committed | A pattern per key format; the code host's secret scanning | When each key is created |
| The login lockout is shared behind the proxy | 5 wrong tries every 5 minutes keep everyone out of the demo | Accept it for the demo, as the README does, or FR-B3 in Stage B | Your decision 5 |
| Does the host offer a hard spend limit and an edge rate limit? | FR-A5 and FR-B13 depend on it | Step 4: the host's vendor page (CO-A8) | Before the demo's deploy step |
| Attack personas are our own ideas | Controls are tuned to attacks their builders imagined | The sealed pack; one persona left out of training | Each gate review |
| Rule values are public, and an attacker can stay just under each one | A catch rate measured only on attacks that cross a rule overstates the controls | Persona rule 7: a variant per rule in the open sets and the sealed packs; dollars per episode against the caps (decision 11) | The Stage C and Stage D simulator freezes |
| The one who leads the build runs the security review in Stage A and completes it in Stages C and D | A gap its builder did not think of stays open | In Stages B, C and D an agent that wrote none of the code under review reruns the injected tests first; in Stage B that agent runs the whole review (its step 36). Decision 10 on an outside test | Each gate review |
| The simulated identity provider's accuracy is assumed | Fraud loss results move with it | Results at three settings; your approval of the base values | The Stage C plan's simulator freeze |
| Scam payments and mule behaviour are not among the agreed personas | FR-D2 and part of FR-D3 have rules but no injected test, and the P2P scorer has no scam to learn from | Decision 9, shared with the Stage D plan's decision 5 | The Stage D plan's first step |
| Counter exactness depends on the store chosen for R3 | Double counts or missed bursts under load | The replay test in the hot-path table; the Stage D plan picks the store (its decision 8) | The Stage D plan's hot-path sizing run |
| 10,000 authorizations per second at 50 ms p99: where it runs and what it costs | R8 may not fit a laptop or CI | The Stage D plan's sizing run on one worker, then its decision 8 | The same sizing run |

Owned elsewhere: real data getting in by accident, and one person reviewing every change.
Both rows are in [cross-compliance.md](cross-compliance.md) (CO-A4, CO-A5, CO-B6, CO-B7;
its decision 11). FR-A7 and FR-B12 are this file's controls for the first.

## Decisions needed from you

- [x] **1.** Confirm two-factor sign-in on your GitHub and Railway accounts, and that `main`
  requires your review and passing CI. Due 2026-12-10 (the Stage A plan's decision 9).
  **Part decided 2026-12-10** (the Stage A plan's decision 9): `main` requires passing CI and no review; GitHub cannot enforce it on this private repository without GitHub Pro, so the merge rule keeps it. **Decided 2026-12-10:** the founder confirmed two-factor sign-in is on for both GitHub and Railway.
- [x] **2.** A standing rule: no agent holds the Railway token or a vendor key. And whether
  the Railway workflow is ever turned on, since its plan job puts the token in reach of a
  pull request before your review (FR-A2). **Decided 2026-12-09:** the rule stands, and the
  workflow stays off until there is something to deploy. When it is turned on, it runs only
  after a merge to `main`, from a protected environment that holds the token and needs your
  approval for each deploy. No pull-request job, and so no branch, ever reads the token.
  Changing `railway-config.yml` to that shape is a step of its own, before
  `RAILWAY_IAC_ENABLED` is set.
- [ ] **3.** Lock files, actions pinned by commit and images pinned by digest, now (FR-A3;
  step 1, by 2026-12-19). **Built 2026-12-10** (`infra/lock-file`, `infra/pin-rest`), pending
  your review.
- [ ] **4.** The demo password: 16 or more random characters, changed after each showing.
- [ ] **5.** The shared login lockout: accept it for the demo. Stage B ends it with per-user
  sign-in (FR-B3); building or buying that is the Stage B plan's decision 5.
- [ ] **6.** The take-down target: offline within 1 hour of noticing.
- [ ] **7.** The velocity rules' starting values, with the Stage C plan's additions (its
  section 9) and the Stage D plan's values (its appendix, A1).
- [ ] **8.** Identity checks: mock only, or a sandbox adapter as well (Stage C plan,
  decision 6). The Stage D plan asks the same for the bank and the card processor (its
  decision 6).
- [ ] **9.** Personas beyond the agreed four: scam payments and mule behaviour, yes or no.
  The Stage D plan's decision 5 asks the same for its attacks F14 and F13.
- [ ] **10.** A penetration test by an outside firm: yes or no.
- [ ] **11.** Attacks just under each rule (persona rule 7): one variant per numbered rule
  in the open sets and in each sealed pack. It makes the packs larger than the Stage C and
  Stage D plans propose today. Due before each plan's simulator freeze.
- [x] **12.** The limits for FR-B15 and FR-B13: 60 and 600 requests a minute, 100 rows a
  page, 1,000 and 1,000 LLM calls a day, 8,000 a month. **Decided 2026-12-09:** confirmed,
  with the 2,000-call audit dropped, since no step makes it (it was 3,000 a day and 10,000
  a month). A step that adds an audit brings its own budget. The monthly ceiling is shared
  with the Stage B plan's decision 8.
- [ ] **13.** Security reviews: who runs each one, as in the table under "Who reviews, and
  when". Me runs Stage A's. In Stages C and D me follows an agent that wrote none of the
  code under review. In Stage B that agent runs the review and me fixes what it finds (its
  step 36). For the demo, the forged-post risk is accepted until Stage B adds form tokens
  (FR-A11). Due 2026-12-10 for Stage A.
