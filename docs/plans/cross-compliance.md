# Plan: compliance across all stages

Date: 2026-12-08 · Status: draft

There are no real customers and there never will be
([decision 0003](../decisions/0003-synthetic-users-only.md)). This file covers what a fully
synthetic system still owes: clear demo labelling, never imitating a real bank or brand, no
real personal data ever, vendor sandbox terms, and fair-lending and model-risk methods
practised on synthetic data.

**Regulation for real customers is out of scope, because there are no real customers**
(decision 0003; requirements, "Not required"). Nothing here is legal advice.

- **Ids.** Parts of this file start with `CO-`. Bare ids (G1–G8, M1–M4, U1–U17, C1–C2,
  R1–R8, O1–O8) are requirements in [requirements-risk-ml.md](requirements-risk-ml.md).
  `ML-` and `FR-` ids are parts of [cross-ml-platform.md](cross-ml-platform.md) and
  [cross-fraud-and-risk.md](cross-fraud-and-risk.md). The Stage B plan writes
  "compliance B4" for CO-B4. An id keeps its number once a stage plan cites it, so the
  retired CO-B1 and CO-B3 are not reused.
- **Owners.** *You* is the founder, *me* is the assistant leading the build, *agent* is a
  coding sub-agent.
- **Numbers.** "Proposed" marks a number for you to confirm. "Estimate" marks a guess.
- **Today** means `main` at commit `db47bf4` (2026-12-08). Section, step and decision
  numbers of the stage plans are as read on that date. Where one has moved, the stage plan
  wins.

## Goal

Nobody could take the system for a real bank, no real person's data is anywhere in it, every
vendor's terms are kept, and the fair-lending and model-risk methods run as if they mattered.

It worked if, at each gate review, there are **0 open rows for that stage** in the
obligations table and **0 stored users without a dataset id** (CO-B6).

**Who checks.** Before each review, me gives every started row of the obligations table a
status: met, with the test or record that shows it, or open. You read the table at the
review. An open row fails the goal, and whatever that row blocks stays blocked.

| Review | When the table is checked |
|---|---|
| Stage A | At the kill/continue review, 2026-12-22 |
| Stage B | With its security review, before the candidate freeze (its day 77) |
| Stage C | Before its exit review |
| Stage D | At its launch check, before you approve the tag; again at its exit review |

## Gates: what turns each part on

| Stage | Gate that turns it on ([README.md](README.md)) | Parts turned on |
|---|---|---|
| A: synthetic pilot, weekly forecasts on held-out synthetic personas | None. Kill/continue review on 2026-12-22 | CO-A1 to CO-A8 |
| B: app with synthetic linked accounts | A's synthetic gates: at least 60% of shortfalls caught 7 days ahead, at most 1 false alarm per user per month | CO-B2 to CO-B10; model risk for forecasts |
| C: simulated small cash advances | B's synthetic gates and 1,000+ synthetic user-months | CO-C1 to CO-C9; model risk in full |
| D: account and debit card, mock-first (vendor sandboxes at most) | C: simulated advance economics work | CO-D1 to CO-D5 |

No part is built before its gate passes. A part blocks only what its row says.

## Scope

- **In:** the five duties in the lead, by stage, each with an owner and what it blocks. This
  file also owns the decision record (CO-C7) and the model-risk tiers.
- **Out (explicitly):**
  - Regulation for real customers, and partner-bank, charter or exam processes (the line
    above).
  - Security controls: [cross-fraud-and-risk.md](cross-fraud-and-risk.md).
  - How fairness, reason-code and calibration numbers are computed:
    [cross-ml-platform.md](cross-ml-platform.md).
  - `docs/compliance/stage-a-consent-and-privacy.md`. It no longer applies, because there
    are no participants; decision 0003 keeps it as a record.

## Obligations: where each starts, who owns it, what it blocks

| # | Obligation | Starts | Owner | Blocked until it is met | Part |
|---|---|---|---|---|---|
| 1 | Every page, screen and exported report says it is a demo with made-up people and money | A | Agent builds; you check | Sharing the demo link or password with anyone | CO-A1 |
| 2 | Every result says it was measured on synthetic data; a fraud result also carries the fraud sentence | A | Agent | Showing any number outside the repo | CO-A2 |
| 3 | The repo's own documents say synthetic-only | A | Me | The Stage A review on 2026-12-22 | CO-A3 |
| 4 | No real person's data in any file, store or prompt, ever | A | You set the rule; agents keep it | Running the importer on any file the generator did not write | CO-A4 |
| 5 | No dataset about real people is brought in from outside | A | You approve each outside source | Using an outside source for generator settings | CO-A5 |
| 6 | No real bank's or brand's name, logo or look on anything a viewer sees | A | You decide; agent sweeps | Attaching a public domain to the demo or the app | CO-A6 |
| 7 | Our own name and look do not collide with a real financial brand | A | You | Attaching a custom domain | CO-A7 |
| 8 | Each vendor's terms are read and summarised before its first account or key | A for hosting and GitHub; B, C, D for the rest | You accept terms; me summarises | Creating that vendor's key | CO-A8, CO-B2, CO-B4, CO-C1, CO-D1 |
| 9 | Every vendor is told the truth: this system will never have real customers | A | You | Any vendor sign-up | CO-A8 |
| 10 | Sandbox at most: no production keys, hosts or live accounts | B | Agent | Merging any vendor client | CO-B5 |
| 11 | Every stored user traces to a dataset id | B | Agent | Loading users into the app database | CO-B6 |
| 12 | No form or endpoint takes a real person's details | B | Agent | Any linking or onboarding screen going live | CO-B7 |
| 13 | Nothing is sent outside: no email, SMS or push | B | Agent | Any notification feature | CO-B8 |
| 14 | LLM prompts carry computed values and merchant names only; LLM text never states a decision | B | Agent | Any LLM call from a deployed service | CO-B4 |
| 15 | The app keeps the least it can about the real people who view it: a username, a password hash and an access log | B | Agent | Inviting any viewer | CO-B10 |
| 16 | Model-risk method: inventory, tiers, cards, independent validation, your sign-off | B for forecasts; C in full | You sign; an agent that did not build the model validates | Promoting any model to live | Model risk by stage |
| 17 | Reason codes for every refusal or lower limit, by the five-step pipeline (U12) | C | Agent builds; you approve the bucket table and the wording | Any underwriting rule or model deciding, even in simulation | CO-C2 |
| 18 | The group attribute (G7) and its proxies are never a feature or a reason; operational flags are never a reason | C | Agent tests; you review flagged features | Training any underwriting model | CO-C3 |
| 19 | Disparate-impact check on the true synthetic group attribute (G7), before every release and weekly | C | Agent runs; you sign | Releasing an underwriting model, rule set or limit policy | CO-C4 |
| 20 | Reason-code parity (U14) and stability (U13) | C | Agent runs; you sign | The same release | CO-C5, CO-C6 |
| 21 | A full, replayable record of every simulated decision | C | Agent | The first simulated advance | CO-C7 |
| 22 | Identities are made up, in formats no real id uses | C | Agent | Any identity check, mock or sandbox | CO-C8 |
| 23 | Simulated money is labelled on every amount and in the ledger; no real payment method exists | C | Agent | Any advance screen | CO-C9 |
| 24 | Test cards and accounts are marked as test; no card number is stored | D | Agent | Issuing any mock or sandbox card | CO-D2 |
| 25 | No screen claims a bank charter, deposit insurance or a partner bank | A as a rule; D where it bites | You | Any Stage D screen | CO-D3 |
| 26 | False declines do not fall much harder on one synthetic group (G7) than another | D | Agent runs; you sign | Releasing the authorization scorer | CO-D5 |

## Stage A

**Synthetic pilot: weekly forecasts on held-out synthetic personas. No gate to start. The
kill/continue review is on 2026-12-22.**

What exists today:

- Every demo page carries the banner "Demo — fake customers, fake money, not a real bank."
  and a footer saying every person, balance and transaction is made up.
- Five tests in `services/demo/tests/test_web.py` assert the banner: on the login page, the
  customer picker, a customer page, the 404 page and the "being seeded" page. **Not
  covered:** `/ops`, the 401 and 429 responses of the login form, and any new route.
- Pages ask search engines not to index them. The ops page says its numbers are measured on
  synthetic data, not on real customers.
- Demo names are 30 first names × 30 last names paired at random: 900 pairs.
- The data guard and `.gitignore` keep data files out of git (FR rules table).

| # | Part | Simplest version that works | Upgrade when | Owner, by when |
|---|---|---|---|---|
| CO-A1 | Labelling everywhere | The banner constant sits in the base template of every service. One test per service walks every route the app registers, signed in and signed out, and every error response. It fails if an HTML response lacks the banner. Today's gap: `/ops`, the 401 and 429 responses, and new routes | A new surface appears (an API response, a file export, a message that can be copied out): the label goes inside the payload itself | Agent, step 1 |
| CO-A2 | Results labelled synthetic | The fixed sentence from ML-S17 on every report, model card and metrics page. A fraud result also carries the fraud sentence (cross-fraud-and-risk.md, "What the fraud numbers can and cannot say"). Results tables in plans say "synthetic" in their heading | The registry starts: it refuses a card without the sentence | Agent, 2026-12-22, in the Stage A plan's gate-report and forecast-record steps (its steps 1a and 4) |
| CO-A3 | Stale wording sweep | Fix the places listed below that still describe real participants | A new stale mention is found: it is fixed in the same PR | Me, in the Stage A plan's step 12 (pull request on 2026-12-17). It must be merged for CONTINUE on 2026-12-22 |
| CO-A4 | The no-real-data rule, written down | Data rule 1 gets the wording below. The data guard stays on. The importer runs only on files the export writer made (ML-S2). The Stage A plan proposes a check in code: the importer and `run.py` stop on data with no dataset id (its forecast-record step and decision 12) | Stage B has a database: CO-B6 counts users without a dataset id | You approve the wording in the review of the Stage A plan's step 12, 2026-12-18, and no later than 2026-12-22 |
| CO-A5 | No outside data about people | Agents never download a dataset that holds individual records, even a public one. A public table of aggregates may be cited as the source of a generator setting, after you approve it | An agent proposes an outside source: it comes to you first | You, standing rule |
| CO-A6 | No real bank or brand | Decide the three findings below. The demo's rule, "No other bank's name or branding", extends to every screen in every stage | A public domain is about to be attached: nothing is left undecided | You decide (decisions 1 to 3). The two lender names go in the Stage A plan's step 1b whatever you decide (step 2). An agent sweeps the rest after decision 1 |
| CO-A7 | Our own name | You search whether "Shortfall" or the demo's look matches a real financial brand. This file does not answer it | A match is found: rename before a custom domain | You, before a custom domain (decision 4) |
| CO-A8 | Vendor terms: hosting and GitHub | `docs/compliance/vendors.md` lists every vendor, one row each, and links a one-page summary per vendor (contents below). You accept terms yourself; agents never click through them. Every sign-up says this system will never have real customers | A vendor changes its terms: its page is read again and re-dated | Me drafts; you accept; step 3 |

**Steps for these parts.** No stage plan carries steps 1 and 3, so they are steps here, each
one branch and one PR. Steps 2 and 4 keep their numbers, but the Stage A plan now carries
them. Sizes: S is up to half a day, M up to 2 days.

| # | Step | Owner | Size | Depends on | By when |
|---|---|---|---|---|---|
| 1 | `compliance/banner-every-route` (CO-A1): one test in `services/demo/tests/test_web.py` walks `app.routes`, signed in and signed out, with a sample value for each path parameter, plus the 401, 429 and 404 responses. Every HTML response must hold the banner | agent | S | — | Before any demo link is shared, and no later than 2026-12-22 |
| 2 | Lender names (CO-A6). Not a branch here: the Stage A plan's step 1b replaces the two bank names in `data/synth.py`, whatever decision 1 says about the other names (its decision 11). A wider sweep is a separate M task, after decision 1 | agent | S | — for the two names; decision 1 for the wider sweep | With the first dataset id (that step merges by 2026-12-11); the wider sweep before a public domain |
| 3 | `compliance/vendor-pages` (CO-A8): `docs/compliance/vendors.md`, with pages for the host and for GitHub. The host's page also answers FR-A5's two questions | me drafts; you accept | S | Decision 6 | Before the next key, and before the demo's deploy step (demo plan, step 10) |
| 4 | Stale wording (CO-A3). Not a branch here: the Stage A plan's step 12 carries all six places of the table below in one pull request | me | S | That plan's step 10 | Pull request on 2026-12-17; merged by 2026-12-22 |

CO-A7 is a search you run, not a branch. Steps 1 and 3 add two pull requests to your
reviews before 2026-12-22, beside the 15 the Stage A plan counts (its decision 9).

**CO-A3: places that still describe real participants.**

| Where | What is stale | Fix | Carried by |
|---|---|---|---|
| Root `README.md` | The stage table (paying participants, a lawyer sign-off); the section "Forecast a real participant"; data rule 1 | Rewrite to decision 0003 and CO-A4 | The Stage A plan's step 12 |
| `docs/compliance/stage-a-consent-and-privacy.md` | Reads as a live draft | A first line: "No longer applies (decision 0003). Kept as a record." | The same step |
| `docs/decisions/0002-demo-on-railway.md` | Showing the demo to participants and a banking partner; Stage B as "the real service" with real sign-in | One line at the top: "Superseded in part by decision 0003." Decision records are not rewritten | The same step |
| `docs/memos/ai-first-neobank.md` | The demand test and the real-customer stages | One line at the top pointing to decision 0003. It stays the source for product and ML design | The same step |
| `docker-compose.yml`, `.dockerignore`, `.gitignore` | Comments about participant data | Reword | The same step |
| `run.py`, `data/importers.py`, `data/schema.py` and their tests | "Participant" in flags, folder names (`data/participants`) and comments | Fix the docstrings now. Rename flags only when Stage B reuses the code | Docstrings: the same step. Renames: the Stage B plan's realism step (its step 15) |

**CO-A4: the wording.** Rule 1 of the README's data rules becomes: "No real person's data,
ever: no real bank export, yours included; no real name with real details; no real account
or card number. Everything is generated."

**CO-A8: what a vendor page holds.** What we use, who holds the account, where the key
lives, and what the vendor's terms say on four points: demo use, automated load, publishing
results, and what the vendor keeps. Each answer cites the vendor's own page and the date
read. An empty answer is an open question.

**CO-A6: three findings.**

1. **Real company names in generated transactions.** The demo shows these descriptions on
   customer pages.
   - `data/synth.py` uses real companies as merchants: ride-share and delivery platforms,
     phone carriers, utilities, insurers, streaming services, retailers and a gym chain.
   - The car-loan bill in `_bills()` names two lenders that are banks.
   - `data/synth.py` also writes descriptions that name a bank-owned payment network
     (transfers in, and one of three rent descriptions), a payment processor's payout, a
     card reader's merchant line and an app store's bill.
   - `data/scenarios.py` writes an auto lender's payment and a hospital's payment plan, each
     under a real company's name, and its `bnpl` scenario names three real pay-later
     providers.
2. **Real banks named as export layouts.** `data/importers.py` and the root README name six
   real banks and apps. They are file formats, and decision 0003 keeps the importer.
3. **Demo names can match real people by chance.** Nothing else about a demo customer is
   tied to anyone.

| Option for finding 1 | Effect | Cost |
|---|---|---|
| Keep the real names | Statements look familiar. Merchant cleaning stays as tested (156,812 raw descriptions map to 69 merchants) | A viewer sees real brands on a fake bank's screens. Whether that is acceptable is your call |
| Replace the two bank names only. The Stage A plan's step 1b does this in any case | The car-loan bill names no bank. Other financial names stay: a payment network that banks own, a payment processor, a card reader's `SQ *` prefix, an auto lender, and three pay-later providers. One of those providers holds a bank licence (the review of this file says so; not checked here) | One line in `synth.py`. Amounts and dates stay the same, so Stage A's numbers should not move; they are re-run to check. The generator version moves (ML-S13; cross-ml-platform.md, decision 3) |
| Replace every financial brand | No bank, lender, payment network, processor or pay-later provider is named. Shops, carriers and the rest stay | S to M: about 10 strings in `synth.py` and `scenarios.py`, the `SQ *` rule in `clean/merchants.py`, and their tests. The numbers are re-run |
| Replace every name with an invented one | No real brand anywhere | An M-size task: the name lists in `synth.py` and `scenarios.py`, the merchant rules and their tests. A new generator major version |

The second option is no longer a choice: the Stage A plan's step 1b replaces the two lender
names whatever you decide. Proposed for the rest: the third or the fourth, decided before a
public domain is attached. The Stage B plan asks the same question as its decision 16. Its
7.2 removes every bank's and bank-owned network's name before its generator freeze and,
until that decision, keeps other real merchant names as plain text. For finding 2, proposed:
the bank names stay in the importer's existing code and tests as format labels, and no
screen shows them (CO-B9). **Decided 2026-12-10: export layouts use the neutral labels
L1–L7 everywhere** (`ml-layout-labels.md`). Everything the Stage A plan adds uses the neutral layout ids
`L1`–`L7` whatever you decide. For finding 3: your decision.

## Stage B

**App with synthetic linked accounts. Turned on when Stage A passes its synthetic gates: at
least 60% of shortfalls caught 7 days ahead and at most 1 false alarm per user per month.**

| # | Part | Simplest version that works | Upgrade when |
|---|---|---|---|
| CO-B2 | Vendor terms before the first key: an aggregator sandbox (Plaid or MX), if one is used at all | Five questions (below), answered from the vendor's own terms in its vendor page (CO-A8). The Stage B plan's default needs no key: our own synthetic aggregator, with a sandbox only for a contract test. It does copy one vendor's field names and call flow, so that vendor's developer-documentation terms get a vendor page first (its step 2 and decision 4) | Any answer is no, or still unclear after one question to the vendor: the synthetic aggregator only |
| CO-B4 | LLM provider and messages | The provider gets a vendor page first (CO-A8): what it keeps of our prompts, and whether it trains on them. Prompts hold only what the list below allows. LLM text is shown under the banner and never states a decision, a limit or a decline reason. Whether an outside LLM API is allowed at all is decision 14 | The provider or the model changes, or the LLM is given a new kind of input: this row is reviewed first |
| CO-B5 | Sandbox at most | Each vendor client takes its host from a list of sandbox hosts held in code, and a test fails on any other host. The app refuses to start with a production host or key, as the demo already refuses default secrets on Railway. No production key is ever requested | A vendor's key format cannot be told apart: that vendor is used through the mock only |
| CO-B6 | Provenance | Every user row carries a dataset id: generator version, settings and seed (ML-S13). Users are created by the seeding scripts only. A daily count of users without an id is shown on the ops page; it must be 0 | The count is ever above 0: the app goes offline until the row is explained and removed (step 6) |
| CO-B7 | No real details in | Sign-up is closed: synthetic customers are created by scripts with made-up names. Viewers are read-only. No email, phone, address or card field exists. The bank-link page lists only made-up banks. A test walks every form and fails on any field that could take a real person's details (lists below) | A feature needs typed input from a viewer (a search box): it is never stored, and the test lists it by name |
| CO-B8 | Nothing sent out | Notifications are rows in an in-app inbox and a recorded outbox; one-time sign-in codes use it too (Stage B plan). No email, SMS or push provider is configured, and a test fails if such a client library is installed (list below) | None planned: there is no one to send to |
| CO-B9 | Invented institution names | The bank-link page and every other screen show made-up bank names. Whatever a sandbox returns in a contract test is never shown to a viewer | A sandbox's terms require its names to be shown: no sandbox is used |
| CO-B10 | Viewer data | Viewers, you included, are the only real people near the system. Stored about each: a username, a password hash, sessions, failed sign-in counts and an access log (Stage B plan, section 6). No email, phone, address or card. Proposed: usernames are handles, not real names; logs are kept 30 days, as the Stage B plan proposes; no analytics script | Anything more is to be stored about a viewer: it is listed here first, and you approve it |

**Steps the Stage B plan carries.** Its build steps carry the tests for CO-B5, CO-B7 and
CO-B8 and the daily count for CO-B6. The two steps below were proposed here and are now in
that plan: step 5 as its step 2 (the other vendor pages ride with its steps 20, 31 and X2),
step 6 as its step 21. They keep the numbers they have here, on from Stage A's:

| # | Step | Owner | Size | Depends on | By when |
|---|---|---|---|---|---|
| 5 | `stage-b/vendor-pages` (CO-A8, CO-B2, CO-B4): a vendor page for the aggregator whose shapes are copied (its developer-documentation terms), for the Stage B host, for the LLM provider, and for an aggregator sandbox if one is used | me drafts; you accept | S each | Step 3; that plan's decisions 4, 7 and 8 | The aggregator's by that plan's day 1; the host's before its deploy step; the LLM provider's before its explain step; the sandbox's before its contract-test step |
| 6 | `stage-b/provenance-stop` (CO-B6): the nightly run counts customer rows without a dataset id. Above 0, the app serves a maintenance page until the row is explained and removed. A test plants one such row and expects the page | agent | S | That plan's scripted-customers step (its step 19), which adds the dataset-id constraint | Before its live cohort is loaded |

**CO-B2: five questions for a sandbox's terms.**

1. May a sandbox back a demo that outsiders can open?
2. May we load our own test data and run automated volume?
3. May sandbox responses be used to test models, and the results published?
4. What must viewers be shown (names, logos)?
5. What does the vendor keep?

**CO-B4: what a prompt may hold.** Computed values and merchant names. Never customer names,
account ids, tokens or raw descriptions. All of it is generated; sending the minimum is the
method being practised.

**CO-B7: the form test's lists** (proposed; kept in the test file, so a change is a
reviewed PR). The test reads every HTML form and the request schema of every route a viewer
can reach.

- **Allowed field names:** `username`, `password`, `code` (the one-time sign-in code), a
  form token, and any field the test lists by name with its reason.
- **Refused in a field's name, id, label or placeholder:** `email`, `phone`, `tel`,
  `mobile`, `address`, `street`, `zip`, `postal`, `ssn`, `social`, `dob`, `birth`, `card`,
  `cvv`, `cvc`, `expiry`, `routing`, `iban`, `account_number`, `first_name`, `last_name`,
  `full_name`.
- **Refused input types:** `email`, `tel`, `file`.

**CO-B8: client libraries the test refuses** (proposed; kept in the test file).

- **Python packages:** `sendgrid`, `mailgun`, `postmarker`, `aiosmtplib`, `twilio`,
  `vonage`, `plivo`, `firebase-admin`, `pyfcm`, `apns2`, `pywebpush`.
- **Imports:** the standard library's `smtplib`, anywhere in a service.
- **npm packages:** `nodemailer`, `@sendgrid/mail`, `twilio`, `web-push`, `firebase-admin`.

CO-B1 and CO-B3 are retired. In the first draft they were a customer privacy policy with
terms of service, and a deletion deadline for customer data. Neither applies, because there
are no customers (decision 0003). The numbers are not reused. Disconnect and delete stay as
product features that scripted customers exercise (cross-ml-platform.md, Stage B, rule 6).

## Stage C

**Simulated small cash advances. Turned on when Stage B passes its synthetic gates and
1,000+ synthetic user-months have run through the app.**

The methods below are the ones regulated lenders use: SR 11-7 model risk management and the
adverse-action rules of ECOA (Reg B) and FCRA (requirements, section 3a). They are named
only as the source of the methods. No regulation applies to a system with no customers; we
build to that standard anyway, on synthetic data, because practising a weaker version
teaches nothing.

| # | Part | Simplest version that works | Upgrade when |
|---|---|---|---|
| CO-C1 | Mocks first; terms only if a sandbox is added | The mock rail and the simulated identity provider need no vendor terms. If you add a sandbox adapter (Stage C plan, decision 6): a row in `vendors.md` first, as in CO-B2 | A sandbox is added |
| CO-C2 | Reason codes (U6, U12) | The five-step pipeline below, run every time a limit is lower than the top tier or an advance is refused. The codes and their fixed text are stored on the decision record | A feature is added: the mapping test forces a bucket for it |
| CO-C3 | What is never a feature or a reason (U12 step 4, G7) | Three exclusions, each with a test (below) | A new flag or attribute is added: it is classified before it merges |
| CO-C4 | Disparate-impact check (G7, U6) | Approval-rate ratio on the true synthetic group attribute, before every release and weekly (below) | The ratio fails: the release is blocked until the cause is found |
| CO-C5 | Reason-code parity (U14) | Twins and matched profiles (below) | Twins differ even once: a defect, fixed before anything else |
| CO-C6 | Reason-code stability (U13) | Jaccard similarity of the top-4 codes under ±2% changes to deposits, at least 0.8 (a proposal in the requirement). Computed by ML-C4 | The score falls under 0.8: buckets are merged or the model is simplified |
| CO-C7 | Decision records (U6, M4) | One append-only row per decision in `services/audit` (fields below). The database refuses updates and deletes. 1,000 sampled records are rebuilt on every release: 100% must match. This file owns the record; ML-C7 points here | Stage D volume: sample by rate, not count |
| CO-C8 | Made-up identities | Names from the invented list; id numbers in a format no real id uses (Stage C plan). If an identity sandbox is added, only the test identities its documentation supplies. No viewer types identity details (CO-B7). Stage D adds a made-up watchlist (below) | A sandbox needs a field we cannot fill with a visibly fake value: that check stays on the mock |
| CO-C9 | Simulated money labelled | Every amount sits under the banner. Ledger entries are marked as mock money. There is no payment link, card form or live payment processor anywhere | None planned |

The memo's pricing rule (a flat fee or tip, shown upfront, never compounding; the model sets
the limit, not the price) is a product rule. The Stage C plan owns it.

**CO-C2: the reason-code pipeline (U12).**

| Step | What happens | Check that it holds |
|---|---|---|
| 1 | Interventional TreeSHAP against a reference sample of approved accounts near the cutoff of the tier offered, not the whole training set | The reference sample's id and size are stored with the model version |
| 2 | Features are summed into fixed reason buckets, using SHAP additivity and one mapping table: for example `INCOME_STABILITY` holds deposit variation, interval variance and the latest change | A test: every feature maps to exactly one bucket, or is marked "never emitted" |
| 3 | Only buckets that push risk up are kept. A bucket is dropped if its raw values are not on the adverse side of the approved-cohort median | Planted cases: a bucket whose values beat the approved median never appears |
| 4 | Protected attributes, proxies and operational flags are never emitted | CO-C3 |
| 5 | Buckets are ranked by size; the top 1–4 map to fixed plain-English text | The text table is versioned and you approve each version. The LLM never writes or rewords it |

TreeSHAP runs in the asynchronous underwriting worker, never on the synchronous path (U15;
ML-C5). Faithfulness, the top code against the generator's true cause, is reported with
every evaluation (U16; ML-C4).

**CO-C3: three exclusions.**

1. **The group attribute (G7).** It lives only in the truth tables (ML-S14). A test fails if
   a feature list, a served vector or a decision record holds it.
2. **Proxies.** Two screens on tuning seeds, with one threshold (proposed: AUC over 0.65, a
   diagnostic and never a model metric).
   - **One feature at a time.** Each feature is screened alone for how well it predicts the
     group attribute. The Stage C plan's planted field, which matches the group 90% of the
     time, must be caught here.
   - **All features together** (proposed). One classifier is trained on the model's whole
     feature list to predict the attribute, and scored on held-out users. It catches a
     proxy that only a combination of features makes.
   - A flagged feature comes to you. It stays only with a written reason in the model
     card.
   - With the attribute tied to income (ML-S5), income features predict it by design, so
     the joint screen is expected to pass 0.65. It prints its AUC and its top features at
     every release. It comes to you the first time, and after that only when the AUC rises
     by 0.05 or more over the last release (proposed). CO-C4 stays the gate.
3. **Operational flags:** experiment cohort, missing enrichment, missing-feature flags. They
   may be model inputs (R5 needs them). They are marked "never emitted", so they cannot
   become a reason.

**CO-C4: the disparate-impact check.**

- **Uses the true attribute.** The memo spoke of proxy groups, because a real lender often
  lacks the true attribute and must infer it. Here the generator assigns it (G7), so the
  check uses the truth and no inferred proxy. The Stage C plan does the same (its 7.7 and
  decision 5). The true ratio is the gate. The ratio that a noisy proxy would show, one
  that matches the true group 80% of the time, is printed beside it as a side report of how
  much a proxy would hide.
- **Decision 0003 words it differently.** Its list of gate measures says "fairness ratios
  on synthetic proxy groups". The requirements cite that decision and are more specific: G7
  puts a true attribute on every synthetic user, and U6 says disparate-impact checks use
  it. So U6 and G7 override that phrase, and this file follows them. Proposed: one dated
  line added under the decision, since decision records are not rewritten: "Amended
  <date>: fairness ratios are measured on the true synthetic group attribute (requirements
  G7, U6); a proxy is a side report only." It is part of decision 15.
- **Measure.** Approval-rate ratio: the lowest group's rate ÷ the highest group's rate. The
  same ratio is reported for the average limit offered. The Stage C plan says who counts
  (its 7.7): an account with 30 or more days of history and no pay source counts as
  refused, so the product rule that leaves freelancers out shows in the ratio.
- **Pass** (proposed). 0.80 or more (Stage C plan, decision 5), with at least 400 applicants
  per group. At 30 per group a 70% approval rate is known only to ±16 points.
- **When.** Before every release of the rules, a model or the limit policy (memo). Weekly on
  matured outcomes (O1).
- **The check is itself tested.** A planted-bias candidate must be blocked. With the
  attribute's tie to cash flow set to zero, an honest model must pass.
- **Truth view,** which only a simulation has: the approval rate per group among users who
  would have repaid (G6), shown beside the observed ratio. The observed ratio must be
  within 0.05 of it, or the gap is explained in the model card (Stage C plan 7.7;
  cross-ml-platform.md, "Truth checks").
- **On a fail.** The release is blocked. An override needs a decision record in
  `docs/decisions/`.

**CO-C5: reason-code parity.**

- **Twins.** The generator emits the same cash-flow history under each group value (ML-S5).
  The decision, the limit and the reason codes must be identical in 100% of twins. That
  proves the attribute reaches nothing.
- **Matched profiles.** Accounts from different groups are matched on persona, income band,
  volatility band and tenure band. Pass (proposed): within matched sets the approval-rate
  ratio is at least 0.95, and no reason code's share differs by more than 5 points.
- **Count and interval for matched profiles** (proposed; the Stage C plan's 7.6 takes its
  parity pass marks from here and prints none of its own).
  - At least 1,300 matched applicants per group; the harness adds users until then
    (ML-S18). Estimate: at a 70% approval rate that puts the ratio's 95% interval at about
    ±0.05. At 400 per group it is about ±0.09, too wide to tell 0.95 from 0.86.
  - The interval is a bootstrap that resamples matched sets. The lower end must be 0.90 or
    more.
  - A reason code's share is judged only where each group has 100 or more uses of it. Its
    difference is printed with an interval.

**CO-C7: fields of a decision record.** Time on both clocks; synthetic user id; dataset id;
model and policy versions; the feature vector as served (ML-B10); score; entitlement;
action; the probability of that action; reason codes and their text. Never the group
attribute (CO-C3).

## Stage D

**Account and debit card, mock-first, with vendor sandboxes at most. Turned on when Stage
C's simulated advance economics work.**

| # | Part | Simplest version that works | Upgrade when |
|---|---|---|---|
| CO-D1 | Mocks first; terms only if a sandbox is added | The card-network simulator (ML-S11) and mock bank services need no vendor terms. A sandbox from a banking-as-a-service provider or a card processor gets a row in `vendors.md` first. The Stage D plan lists the kinds of sandbox (its decision 6) and names no vendor until its sandbox terms have been read. One more question for it: is a sandbox offered to a system that will never go live? We say so at sign-up (CO-A8) | You decide to add a sandbox |
| CO-D2 | Test cards and accounts marked; no card numbers | Every card image, account number and statement says "test". Cards are tokens; no card number is stored, test numbers included (decision 0001, rule 1). The data guard blocks 13–19 digit runs in commits | None planned |
| CO-D3 | No bank claims | No page, title or document says Shortfall is a bank, holds deposits, is insured or has a partner bank. A test searches every template for those claims (words below). The banner already says "not a real bank" | A new product word is proposed: it comes to you first |
| CO-D4 | No real card network's marks | Card art is our own. A real network's marks appear only if a sandbox's terms allow it, which is an open question | A sandbox is added |
| CO-D5 | False declines by group (G7) | For the authorization scorer: the false-decline rate among good authorizations, per group, highest ÷ lowest 1.25 or less (Stage D plan 7.2, release check 6, and its decision 9). The attribute comes from the truth tables and is never a feature (CO-C3). Proposed here: 400 or more false declines per group (ML-S18), and a planted-bias scorer must be blocked, as in CO-C4. For the P2P scorer the same ratio on good payments held is reported, not gated | The ratio fails: the release is blocked until the cause is found |

**CO-D3: the words the test searches for** (proposed; kept in the test file). Case is
ignored, and a match fails the build. A sentence that denies a claim, such as "not
insured", passes only if the test lists its exact text.

- `FDIC`, `NCUA`, `insured`
- `chartered`, `charter`, `licensed`, `regulated by`
- `partner bank`, `banking services provided by`, `is a bank`, `deposits are held`

**CO-C8 in Stage D.** The watchlist is made up too. It never holds an entry from a real
list or a real person's name, and no document images are collected (Stage D plan, section
8).

Fraud and dispute methods practised on injected attacks are in
[cross-fraud-and-risk.md](cross-fraud-and-risk.md), Stage D. Account opening and disputes
practise the steps a real program would run: an identity check, a watchlist screen and a
dispute process with time limits, all against mocks. The steps and the limits are settings
in the Stage D plan (its decisions 5 and 12). They are not a reading of any rule.

## Model risk by stage

Tiers (proposed). Every model in the index of [cross-ml-platform.md](cross-ml-platform.md)
has one:

| Tier | What the model does | Models (names from the model index) |
|---|---|---|
| 1 | Decides simulated money or blocks a simulated user | Rules before labels; overdraft-cover underwriting; earned-wage-advance underwriting; the limit policy; payroll checks; repayment timing; the authorization scorer; the P2P scorer; the cover half of "cover and forecast on in-account data". Also the rules outside the index: the velocity rules and the early-pay rule |
| 2 | Produces numbers a user sees, or orders work for simulated staff | Merchant cleanup; the income profile; recurring detection; the balance simulation; the alert rule; the shortfall classifier; the range forecaster; cold-start priors; review-queue ranking; the forecast half of "cover and forecast on in-account data" |
| 3 | Produces wording | The weekly message; the LLM explanation |

Tier 1 has two columns below. The two underwriting models carry everything. The other
tier-1 models are rules, checks, a policy and scorers: they skip the family ladder and the
reason-code pipeline, and their group check differs.

| What must exist before a model goes live | Tier 3 | Tier 2 | Tier 1: the two underwriting models | Tier 1: the rest |
|---|---|---|---|---|
| A row in the registry: name, owner, version, dataset ids, status (ML-B4) | Yes | Yes | Yes | Yes |
| The limitation line (ML-S17); on a fraud result the fraud sentence too (CO-A2) | Yes | Yes | Yes | Yes |
| A baseline beaten on seeds not used for training or tuning | The template message | Its baseline in the model index | The full ladder (U8); the logistic model ships if the GBM does not win | Its baseline in the model index |
| Segment review with counts (ML-B7) | — | Yes | Yes | Yes |
| Calibration by segment and cold-start stage (U11) | — | Where it outputs a probability | Yes | The two scorers; the others output no probability |
| Monotonicity table and sweep test (U10) | — | Where constrained | Yes | Where constrained |
| Model card (U17; decision 0001, rule 4, requires it for credit models) | — | Short | Full | Full |
| Reason-code pipeline, stability, parity and faithfulness (U12–U14, U16) | — | — | Yes | — |
| Group check on G7 | — | — | CO-C4 | Rules before labels, the limit policy and payroll checks: CO-C4, which reads the final decision. The authorization scorer: CO-D5. The others: reported by group, not gated |
| Independent validation: an agent that did not build the model reruns the evaluation from the dataset id | — | Yes | Yes | Yes |
| Rollout (O7) | 14 days in shadow, then on (Stage B plan 7.8) | Shadow, 1%, 10%, 100% | Shadow, 1%, 10%, 100% | Shadow, 1%, 10%, 100% |
| Monitoring plan and a playbook per alert (O1–O5, O8) | The suite reruns | Yes | Yes | Yes |
| Review queue with a 5–10% audit sample (O6) | — | — | Yes | Yes |
| Your sign-off | Yes | Yes | Yes | Yes |
| Rollback drill (cross-ml-platform.md, "Monitoring, review and rollout") | — | Once in the stage | Every release | Every release |

| Stage | What turns on |
|---|---|
| A | The existing forecast is held to three rows: the model index in cross-ml-platform.md is the inventory, results carry the limitation line, and gate numbers come from the gate protocol (ML-A2) |
| B | The registry, and tiers 2 and 3 in full |
| C | Tier 1, with CO-C2 to CO-C7 |
| D | Tier 1 for the authorization scorer and the P2P scorer, with the latency and fallback gates of O7, and CO-D5 |

Change control: a change to a threshold, a feature table, reason text or a simulator
assumption is a pull request you review. CODEOWNERS already sends `/docs/compliance/` and
`/ml/src/shortfall_ml/` to you. There is no second reviewer yet (Stage C plan, decision 11).

## Costs

| Item | One-time | Monthly | Source or "estimate" |
|---|---|---|---|
| Legal review | $0 planned | $0 | None is required by this plan. An optional hour on the labelling and the name: price not known; quote needed |
| Vendor sandboxes | Not known | Not known | Open until each vendor's terms are read. Mocks cost $0 |
| Your time, Stage A | About 2 hours | — | Estimate: approve the data-rule wording, decide CO-A6, run the name search, read the vendor pages |
| Your time, each release from Stage C | — | About 1 hour per release | Estimate: sign the card, the fairness report and the reason table |
| Agent work | Steps 1, 3, 5 and 6 are S tasks (steps 2 and 4 are counted in the Stage A plan); the wider name sweep is S to M | — | Estimate |

## Risks and open questions

| Risk or question | Impact | What would settle it | By when |
|---|---|---|---|
| A viewer takes the demo for a real bank. Today the banner is tested on 5 pages, not on `/ops` or the 401 and 429 responses | Harm to that person; harm under our name | Step 1: the test on every route (CO-A1); CO-D3 | Before any link is shared |
| Real brands appear in generated transactions: two banks, a bank-owned payment network and other financial names among them | A fake bank's screens show real names | The two bank names: the Stage A plan's step 1b, whatever you decide. The rest: your decision in CO-A6 (decision 1) | Two bank names: 2026-12-11, when that step merges. The rest: before a public domain is attached |
| "Shortfall" may match a real financial brand | A rename after launch of a public page costs more | Your search; an optional lawyer hour | Before a custom domain |
| A vendor's terms may forbid a public demo, automated load or published results | We break terms or lose the sandbox | The vendor pages (steps 3 and 5); the mock as fallback | Before each key |
| Will a vendor give a sandbox to a system that will never launch? | No sandbox at Stage D | Ask at sign-up (CO-A8, CO-D1); mocks otherwise | Before the Stage D plan's sandbox step |
| Real data gets in by accident: your own export, a typed detail, an outside dataset | Decision 0003 is broken | CO-A4, CO-A5, CO-B6, CO-B7 and the data guard | From now |
| Stale documents still describe real participants. The root README still explains how to import a real export | A reader is misled, or an agent follows the old steps | CO-A3: the Stage A plan's step 12, all six places | 2026-12-22 |
| Demo names can match real people by chance (900 pairs) | Someone finds their name in a fake bank | Your decision 3: keep, or switch to plainly invented surnames | Before a public domain is attached |
| What the host's logs keep about viewers | Viewer addresses may be stored outside our code | The host's vendor page (step 3) | Before any link is shared |
| From Stage B, viewers have accounts: a username, a password hash and an access log | Small, but it is data about real people in a system that promises none about customers | CO-B10: handles only, no contact details, logs kept 30 days; your approval | Before any viewer is invited |
| Requirements section 7 says "no real vendors in the loop". An outside LLM API is a real vendor | The LLM step may have to wait, or run on a model we host | Your decision 14 (shared with the Stage B plan's decision 8) | Before the first LLM call |
| Decision 0003 says "proxy groups"; requirements U6 and G7, this file and the stage plans gate on the true attribute | Two agreed documents disagree, and a reader may build the weaker check | The one-line amendment (CO-C4; decision 15) | Before the Stage C plan is agreed |
| The joint proxy screen flags by design once the attribute is tied to income | A flag on every release teaches you to ignore it | CO-C3's rule: after the first flag, only a rise of 0.05 or more over the last release comes to you | The Stage C plan's fairness-gate step |
| The reason wording, the 0.80 ratio and the parity numbers have had no outside review | Our methods may differ from practice | Your decision 12 on an outside review | Before the Stage C plan is agreed |
| One owner reviews every compliance change | A mistake passes unreviewed | A second reviewer: decision 11 (the Stage C plan's decision 11) | Before Stage C's gate |

Owned elsewhere: a group attribute tied to nothing makes every fairness ratio pass. That
row is in [cross-ml-platform.md](cross-ml-platform.md) (ML-S5; its decision 9).

## Decisions needed from you

- [x] **1.** Merchant names in generated data (CO-A6). The two bank names are replaced in
  any case, before any Stage A dataset id exists (Stage A plan, step 1b and decision 11).
  For the rest: keep, replace every financial brand, or replace them all (proposed: one of
  the last two, before a public domain is attached). The Stage B plan's decision 16 and
  the Stage D plan's decision 14 are the same question. **Partly decided 2026-12-09:** this
  plan describes those names and does not quote them, and the five strings named in
  finding 1 (the processor, card reader, app store, auto lender and hospital) are replaced
  with invented ones in the Stage A plan's step 1b, with the lender names, under version
  1.2.0. **Decided 2026-12-10:** replace every real brand with invented names. Done in
  generator 1.3.0 (`ml-invented-names.md`): amounts, dates and Table A unchanged.
- [x] **2.** Export layouts: keep the bank names as format labels in the importer's existing
  code and tests, with no screen showing them (proposed), or rename them there too. The
  Stage A plan's export writers do not wait for the answer: everything that plan adds uses
  the neutral ids `L1`–`L7`. Due 2026-12-10, with decision 1. **Decided 2026-12-10: export
  layouts use the neutral labels L1–L7 everywhere.** Done in `ml-layout-labels.md`: the
  importer, its tests, `test_run.py` and the README name no bank or app; detection and
  Table A unchanged.
- [ ] **3.** Demo display names: keep the 900 pairs, or switch to plainly invented surnames.
  Due before a public domain is attached; proposed: at the review on 2026-12-22.
- [ ] **4.** Run the name search for "Shortfall" (CO-A7), and say whether you want a lawyer's
  hour on the name and the labelling. Due before a custom domain; proposed: 2026-12-22.
- [ ] **5.** Approve the new wording of data rule 1 (CO-A4) and the standing rule on outside
  data (CO-A5). Decisions 1, 2 and 5 touch Stage A (its decision 11); the wording is
  approved in the review of that plan's step 12, on 2026-12-18, and no later than
  2026-12-22.
- [ ] **6.** Confirm that you alone accept vendor terms, and that every sign-up says there
  will never be real customers (CO-A8). Due before the next key or the demo's deploy step,
  whichever is first; proposed: 2026-12-10.
- [ ] **7.** Fairness numbers (CO-C4, CO-C5): ratio 0.80, 400 applicants per group, matched
  ratio 0.95 with its interval's lower end at 0.90 on 1,300 matched applicants per group,
  5 points on reason shares. The Stage C plan's decisions 1 and 5 carry the first two.
- [ ] **8.** The proxy screens' threshold, AUC 0.65, for one feature and for all together
  (CO-C3). Due before the first underwriting model is trained (the Stage C plan's
  fairness-gate step).
- [ ] **9.** Approve the reason bucket table and its wording, each version (CO-C2). The
  first version is due before any underwriting rule or model decides.
- [ ] **10.** The tiers, and that an agent who did not build a model validates it. Due
  before Stage B's first model release; proposed: at the review on 2026-12-22.
- [ ] **11.** A second reviewer for compliance paths: who. Due before Stage C's gate (the
  Stage C plan's decision 11).
- [ ] **12.** Any outside review of the Stage C methods: yes or no. Due before the Stage C
  plan is agreed.
- [ ] **13.** Viewer accounts (CO-B10): handles for usernames, no contact details, logs kept
  30 days. Due before the Stage B plan's sign-in step merges.
- [ ] **14.** Whether an outside LLM API is allowed under requirements section 7 (CO-B4;
  shared with the Stage B plan's decision 8).
- [ ] **15.** Confirm that the fairness gate reads the true group attribute (G7), with the
  80%-accurate proxy as a side report only (CO-C4), and approve the one-line amendment to
  decision 0003. The Stage C plan's decision 5 asks the same.
- [ ] **16.** False declines by group (CO-D5): 1.25 for the authorization scorer (the Stage
  D plan's decision 9), 400 false declines per group, and the P2P scorer reported but not
  gated. Due when the Stage D plan is agreed.
- [ ] **17.** The lists the tests use: CO-B7's fields, CO-B8's libraries and CO-D3's words.
  Confirm or edit each one on the PR that adds its test.
