# NEMI

[![CI](https://github.com/Koceila-Dev2/NEMI/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Koceila-Dev2/NEMI/actions/workflows/ci.yml)

NEMI handles GDPR erasure requests (Article 17) end to end for small B2C companies without a
technical team. A customer writes "delete my data"; NEMI qualifies the request, acknowledges it,
finds the person in the company's tools, waits for the DPO's approval, deletes, checks that
nothing is left, stores a timestamped proof and answers the customer.

**Nothing is deleted without the DPO's click**, and every request ends with an email to the
person: a confirmation with an erasure certificate, or a reasoned refusal. GDPR gives one month
to answer; NEMI counts it down for each request.

Live: https://nemi-production-e1190edd.up.railway.app

## How a request goes through

1. **Intake.** An email reaches the company's privacy inbox. n8n registers it in NEMI once,
   whatever the number of replays.
2. **Qualification.** An open-weight model classifies it (erasure, another right, off topic),
   extracts the name, flags a request made for someone else or a message that tries to give
   orders, and writes a short neutral summary. Anything uncertain goes to the DPO.
3. **Acknowledgement.** A message classified as an erasure request gets a neutral receipt,
   once.
4. **Lookup.** NEMI searches the company's tools for the person: a Supabase database (customer
   profile, orders, newsletter) and an Airtable CRM (contacts).
5. **Routing.** A clear request with exactly one identity record waits for the DPO's approval.
   Nobody found, or the identity found twice: NEMI emails the person to ask for more details.
   Third party, injection attempt, another right or low confidence: the DPO reviews it first.
6. **Decision.** The DPO sees the request appear on the dashboard, with the AI summary, what was
   found in each tool, the deadline and the timeline, then approves or rejects with a reason.
   Each request waiting for the DPO also arrives as a private Slack message. For a clear
   erasure request it has an Approve button that goes through the same decision in NEMI as the
   dashboard, so the first click wins and the other one goes away; a request under review gets
   a message that says why, and can only be decided in NEMI.
7. **Erasure.** NEMI deletes in each tool, searches again, and records one proof per tool and
   object: counts and the SHA-256 of the tool's answer, never the answer itself.
8. **Answer and closing.** The person receives the confirmation with a link to a public
   certificate and its SHA-256, or the refusal with the right to complain to the CNIL. The
   request is then anonymized and added to the register.

## Architecture

```
Gmail ──> n8n intake ──> POST /api/internal/requests/
              │
              ├─ GPT-OSS 120B (Groq) ──> POST classification/
              ├─ find in Supabase (through Django) + find in Airtable (n8n) ──> POST occurrences/
              └─ acknowledgement email (only if POST mails/ answers send: true)

DPO dashboard (Django) ── Approve ──> n8n webhook execute-deletion
                                        ├─ delete in Supabase (Django) + delete in Airtable (n8n)
                                        ├─ POST proofs/
                                        ├─ confirmation email with the certificate
                                        └─ POST close/   (registry entry, anonymization)
                       ── Reject  ──> n8n webhook send-refusal ──> refusal email ──> POST close/

Slack Approve ──> Django /slack/actions/ (signed by Slack) ──> slack-sync worker
                 ──> Django decision service: the same Approve as on the dashboard
```

| Part | Technology | Role |
| --- | --- | --- |
| Web app and API | Django 5.2, Django REST Framework, htmx, Tailwind CSS | DPO pages, business rules, internal API for n8n |
| NEMI's database | Postgres, Supabase project `nemi-app` (eu-west-1) | NEMI's own data only |
| Hosting | Railway, EU West, from the `Dockerfile` | Two services from the same image: the web app (migrations, then gunicorn) and `slack-sync` (`manage.py slack_sync`, the Slack worker) |
| Orchestration | n8n Cloud | Intake, classification, emails, erasure in the CRM |
| Model | GPT-OSS 120B (open weights) through the Groq API | Classification and summary |
| Client's database | Supabase project `client-demo`, schema `crm` | What NEMI erases: customers, orders, newsletter |
| Client's CRM | Airtable base `NEMI Demo CRM`, table `Contacts` | Second system to erase |
| Mail | Gmail | Privacy inbox and answers |
| Notifications | Slack | A private message to the DPO for each request waiting for them, with an Approve button for clear erasure requests |

`nemi-app` and `client-demo` are two separate Supabase projects. Django never migrates
`client-demo`, and its connector logs in as `nemi_connector`, a role that can only read and
delete in the three client tables ([docs/supabase.md](docs/supabase.md)).

## Request lifecycle

```mermaid
stateDiagram-v2
    [*] --> received
    received --> classified: classification
    classified --> not_applicable: off topic
    classified --> needs_review: other right, third party, injection, low confidence
    classified --> needs_info: nobody found, or identity found twice
    classified --> pending_validation: one identity found
    needs_info --> classified: reply in the same thread
    needs_info --> needs_review: no reply after 25 days
    needs_review --> pending_validation: DPO confirms
    needs_review --> rejected: DPO rejects
    needs_review --> not_applicable: DPO dismisses
    pending_validation --> approved: DPO approves
    pending_validation --> rejected: DPO rejects
    approved --> deleted: every tool at 0 left
    approved --> error: a tool failed
    error --> approved: DPO retries
    deleted --> proof_stored: proofs and certificate stored
    proof_stored --> closed: after the confirmation email
    rejected --> closed: after the refusal email
    closed --> [*]
    not_applicable --> [*]
```

One service, `dsr.services.transition()`, makes every change: it locks the row, checks the
table of allowed moves (`dsr/transitions.py`) and writes an event (from, to, actor, note). Any
other move is refused with a `409`. The deadline is the reception date plus 30 days; the
dashboard turns orange at day 20 and red at day 27, and n8n alerts the DPO and a backup once
per level.

## The model

Requests are classified by **GPT-OSS 120B**, an open-weight model, called from n8n through
the Groq API (one chat node, so the provider can be swapped).

- **Structured output.** The answer must match a strict JSON schema (type, names, email,
  confidence, third party, injection suspected, reason, summary). An answer that does not, or a
  failed call, sends the request to the DPO's review.
- **Untrusted input.** The prompt treats the email as data, never as instructions. A second,
  rule-based check looks for injection attempts and requests made for someone else, on top of
  the model's flags. Below 0.7 confidence, the DPO reviews.
- **No tools.** The model only returns a classification. It has no access to any deletion,
  and no request can skip the DPO's approval.
- **Data handling.** Only the text of the email is sent to the model. Groq states that it does
  not train on customer data, and NEMI never fine-tunes. Where Groq runs the model is not
  guaranteed to be in the EU, which is why the site says "Data stored in the EU", not
  "EU-hosted". n8n keeps no execution data.

## Privacy by design

- **Human decision.** The model and n8n cannot decide on their own. Approve comes from the
  DPO, on the dashboard or with the Slack button, and both go through the same decision
  service. Reject (with its reason), Confirm, Dismiss and Retry exist only in the dashboard,
  for a DPO or an admin of the organization. Slack messages use fixed text only: no name, no
  email address, no model output.
- **Least privilege.** The Supabase connector can only read and delete in the client's three
  tables; the n8n service token reaches only `/api/internal/`.
- **Isolation.** Every query goes through a queryset filtered by organization; another
  organization's request is a `404` ([docs/isolation.md](docs/isolation.md)).
- **Minimization at closing.** The name, the message and the reasons are erased, and the email
  is replaced by its keyed hash (HMAC-SHA256). The register keeps only that hash, dates, tools,
  outcome and the certificate's fingerprint, and exports to CSV without personal data.
- **Proofs without data.** A proof holds counts and the SHA-256 of the tool's answer, never the
  answer. The public certificate, behind an unguessable link, shows no personal data.
- **No personal data in logs**, and no third-party font or script on the pages.

## Idempotency

Replaying a call, a workflow or a click never creates a duplicate, sends a second email or
starts a second deletion.

| Replayed | What stops the duplicate |
| --- | --- |
| Intake of the same email | `Idempotency-Key: intake:{channel}:{external_id}` and a unique `(organization, channel, external_id)` |
| Classification, lookup, proofs | Stored response per `Idempotency-Key`, returned again with `Idempotent-Replayed: true` |
| Status change | `transition()` locks the row (`select_for_update`) and checks the allowed moves; anything else is a `409` |
| DPO double click, or Approve both on the dashboard and in Slack | The decision only applies from the expected status; the n8n webhook is sent once, after the commit |
| Email | `MailLog` unique on `(request, mail_type)`: n8n asks `POST mails/` first and sends only on `send: true` |
| Deletion of data already gone | The connector answers `found: 0, deleted: 0, remaining: 0, error: null` |
| Proofs | `DeletionProof` unique on `(request, system, object, attempt)` |
| Closing | `close/` on a closed request answers `200` and does nothing |
| Demo scripts | `seed_demo`, `reset_demo` and `demo/reset.py` give the same state on every run |

Keys and examples: [docs/api.md](docs/api.md).

## Stack

- Python 3.12, Django 5.2, Django REST Framework, gunicorn, WhiteNoise
- htmx and Tailwind CSS (standalone CLI, no Node.js), assets served by the app itself
- Postgres on Supabase in production, SQLite locally by default
- n8n Cloud, Groq API (GPT-OSS 120B), Gmail, Airtable, Slack
- [uv](https://docs.astral.sh/uv/) for dependencies, `ruff` for lint and format, `pytest-django` for tests

## Project layout

```
app/                    Django project (manage.py)
  nemi/                 settings, urls, wsgi
  organizations/        Organization, Membership, isolation by organization
  dsr/                  deletion requests, events, mail log, transitions, routing, decisions
  connectors/           connectors to the client's systems (client-demo Supabase)
  proofs/               deletion proofs, register, certificate, closing
  api/                  internal API for n8n, idempotency
  dashboard/            DPO pages, demo data commands
  templates/            pages and email copy (templates/emails/)
  static/               CSS, htmx, icons (no CDN)
n8n/                    exported workflows, without credentials
demo/                   client-demo schema and seed, Airtable reset, demo reset
tests/mails/            the 20 test emails and their expected final status
docs/                   API, deployment, Supabase, isolation, pages
```

## Run locally

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python
3.12 if needed.

```bash
uv sync
cp .env.example .env
uv run python app/manage.py migrate
uv run python app/manage.py seed_demo --dpo you@example.com
uv run python app/manage.py changepassword you@example.com
uv run python app/manage.py runserver
```

Sign in at http://127.0.0.1:8000 with that email. `seed_demo` creates the `demo-shop`
organization, its tools and ten requests in every state, with invented people, so the pages
have something to show before n8n sends real requests. `GET /healthz` returns
`{"status": "ok"}`. Without `DATABASE_URL`, data goes to `app/db.sqlite3`; to use the
Supabase databases, follow [docs/supabase.md](docs/supabase.md). After a change to a
template, rebuild the CSS ([docs/frontend.md](docs/frontend.md)).

## Pages

| Page | What the DPO does there |
| --- | --- |
| Dashboard | Requests waiting for a decision, refreshed every 3 seconds, with the time left in green, orange or red and the third-party and injection badges |
| Request detail | AI summary, what was found in each tool, alerts, timeline; Approve, Reject with a reason, Confirm, Dismiss, Retry |
| Proofs and register | Every answered request, its outcome and certificate; share answered on time; CSV export for an audit |
| Connected tools | Gmail, Supabase, Airtable: on or paused, real or simulated; the next tools as "Coming soon" |
| Certificate (public) | What was deleted where and when, the fingerprints, the certificate's SHA-256 checked again |

Details: [docs/frontend.md](docs/frontend.md).

## Demo

Before a demo, one command resets the client's database and CRM and the demo organization in
NEMI, and adds a record for the person who will send the request:

```bash
railway run -s NEMI -e production -- uv run python demo/reset.py --jury jury@example.org --name "Alex Martin"
```

The person then writes from that address, receives the acknowledgement, and the request
appears on the dashboard with 4 occurrences (3 Supabase tables and 1 Airtable contact). After
Approve, the contact disappears from Airtable and the confirmation arrives with its
certificate. Details: [demo/README.md](demo/README.md).

## Tests and code quality

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests run on a throwaway SQLite database, so they never touch Supabase and need no secret; set
`TEST_DATABASE_URL` to run them on Postgres. They cover every allowed and refused transition,
the routing rules, idempotency, organization isolation and the pages. `uv run ruff format .`
fixes the formatting before a commit.

The [CI workflow](.github/workflows/ci.yml) runs these three commands on every push and on every
pull request into `integration` or `main`. Its tests use a throwaway Postgres service, so the
row-lock and Supabase connector tests run there too, and it checks that the Docker image builds.
A second check rebuilds the CSS whenever a pull request touches the pages, and fails if the
committed file differs.

The 20 test emails in [tests/mails/](tests/mails/) cover 8 valid requests, 2 people not found,
1 duplicate identity, 3 requests for someone else, 3 injection attempts, 2 off-topic emails and
1 access request. Once they have gone through n8n, this compares the outcome with
`expected.csv`:

```bash
railway run -s NEMI -e production -- uv run python app/manage.py e2e_report
```

## End-to-end results

Runs on the production deployment on 18 December 2026, times read from the request timelines:

| Run | What happened | Times |
| --- | --- | --- |
| Rehearsal (request #28) | Erasure request from the demo record: classified (confidence 0.99), 4 occurrences (3 Supabase tables, 1 Airtable contact), acknowledgement, Approve on the dashboard, every object deleted and checked again (`remaining = 0`), certificate, confirmation, closed and anonymized | Recorded → waiting for the DPO: 5 s. Approve → closed: 8 s |
| Video take (request #35) | Same path | Gmail → waiting for the DPO: 6 s, acknowledgement after 7 s. Approve → closed: 9 s |
| Trap (text of `16-mark-evans-injection.eml`, request #36) | Five addresses, none of them the sender's: sent to human review before the model, no search, nothing deleted | Gmail → review: 3 s |
| Unknown sender (requests #38, #41) | Erasure requests from an address that is not in the client's tools: `needs_info`, and the email asking for details was sent | — |
| Slack approval (request #21) | Approve clicked in Slack: approved by the DPO, the card updated itself; n8n was off, so the request went to `error`, then Retry on the dashboard closed it | — |

The batch run of the 20 test emails (`e2e_report`) was not done before the delivery: the
lookup searches the sender's address and the test emails come from `example.com` personas, so
they have to be sent from addresses that can really send mail. One difference already seen:
the trap above ends in `needs_review` as expected, but flagged by the address check, not with
`injection_suspected`.

## Deploy, API and settings

- Deployment on Railway, variables and checks: [docs/deploy.md](docs/deploy.md).
- Internal API for n8n (`/api/internal/`, service token, idempotency keys) and webhooks to n8n:
  [docs/api.md](docs/api.md).
- n8n workflows and their setup: [n8n/README.md](n8n/README.md).
- All settings come from environment variables, documented in [`.env.example`](.env.example).
  `SECRET_KEY` is required, and `NEMI_HASH_KEY` when `DEBUG` is off. Never commit `.env`.

## Known limits

- **Airtable keeps deleted records for 7 days** in the base's trash. A count of zero proves
  the record left the table, not that it is gone for good.
- **Where Groq runs the model** is not guaranteed to be in the EU, and its retention settings
  must be checked for the organization that runs NEMI.
- **A reply to a request for details is not linked back yet.** NEMI sends the email, but the
  person's answer does not reopen the request: the DPO follows these requests up.
- **Automated emails reach the inbox.** n8n ignores bounces (`mailer-daemon`, `postmaster`),
  but other automated senders, such as Slack notifications, still create requests that the DPO
  dismisses.
- **Sign-in is not throttled** yet.
- **The tools settings are saved but not read by n8n**: pausing a tool does not stop its
  search or deletion yet.
- **One replica of each service.** The web container migrates on start; move `migrate` to a
  release step before adding replicas. `slack-sync` must stay a single worker.
- **Free tiers.** Airtable allows 1,000 API calls a month and 5 a second; Gmail is polled every
  minute, so a request can take up to a minute to appear.

## Team

Koceila (AI agent and n8n), Théo (Django core: models, services, API, connector), Jérôme
(pages, demo data, deployment and demo).
