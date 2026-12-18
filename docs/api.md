# Internal API (n8n → Django)

Base path: `/api/internal/`. JSON in, JSON out (`Content-Type: application/json`).
The full contract (statuses, transitions, models) is in `docs/contract.md`.

## Authentication

Every call sends the service token:

```
Authorization: Bearer <N8N_SERVICE_TOKEN>
```

No token or a wrong token: `401`. The token is set in Django's `N8N_SERVICE_TOKEN` and stored in
n8n as a credential, never in a workflow export.

## Idempotency

`POST requests/` requires an `Idempotency-Key` header (missing: `400`). On `classification/`,
`occurrences/` and `proofs/` the header is optional: send it to get stored replays; without it the call
still works, and replaying the same call changes nothing. The first successful
response is stored for that key, and a replay with the same key returns it again, with the
header `Idempotent-Replayed: true`, without doing anything. Errors are not stored: fix the body
and retry with the same key.

| Call | Idempotency-Key |
| --- | --- |
| `POST requests/` | `intake:{channel}:{external_id}` |
| `POST classification/` | `classify:{request_id}:{message_id}` |
| `POST occurrences/` | `lookup:{request_id}:{message_id}` |
| `POST proofs/` | `proofs:{request_id}:{attempt}` |

`POST mails/`, `POST requests/{id}/slack/` and `POST close/` are idempotent by construction and need no key.

## Status of each endpoint

| Endpoint | State |
| --- | --- |
| `POST requests/` | real |
| `POST requests/{id}/mails/` | real |
| `POST requests/{id}/slack/` | optional, requires Slack configuration |
| `GET requests/by-thread/{thread_id}/` | real |
| `GET requests/due-soon/?days=20` | real |
| `POST requests/{id}/classification/` | real |
| `POST requests/{id}/occurrences/` | real (routing rules below) |
| `POST requests/{id}/transitions/` | real |
| `POST connectors/supabase/find/` | real (client-demo, `crm` schema) |
| `POST connectors/supabase/delete/` | real, only on an `approved` request |
| `POST requests/{id}/proofs/` | real |
| `POST requests/{id}/close/` | real |

Unknown request id: `404`. Invalid body: `400` with the field errors. A status change the
contract does not allow: `409` with the current status,
`{"detail": "Transition from received to approved is not allowed.", "status": "received"}`.
Asking for the status the request already has is a no-op: `200`, nothing recorded.

## Examples

```bash
BASE=http://127.0.0.1:8000/api/internal
TOKEN=<N8N_SERVICE_TOKEN>
```

### Create a request

```bash
curl -s -X POST $BASE/requests/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: intake:email:18c2f0a1b2" \
  -d '{"organization_slug": "demo-shop", "channel": "email", "external_id": "18c2f0a1b2",
       "thread_id": "18c2f0a1b2", "sender_email": "jane@example.com",
       "raw_text": "Please delete my data.", "received_at": "2026-12-16T09:00:00Z"}'
```

`201 {"request_id": 1, "status": "received"}` the first time. The same message again, even with
another key, gives `200` with the same body and creates nothing. `channel` is `email` or `form`.

### Ask before sending a mail

```bash
curl -s -X POST $BASE/requests/1/mails/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"mail_type": "acknowledgement"}'
```

`201 {"send": true}` the first time: send the mail. Then `200 {"send": false}`: do not send.
`mail_type` is one of `acknowledgement`, `needs_info`, `confirmation`, `refusal`,
`dpo_alert_review`, `dpo_alert_d20`, `dpo_alert_d27`, `dpo_alert_error`.

### Register a private Slack review

```bash
curl -s -X POST $BASE/requests/1/slack/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{}'
```

This endpoint is idempotent by construction. A one-to-one binding allows at most one
review record per request. Replays return the current status. For `pending_validation`
or `needs_review`, the worker publishes a private card. Only eligible erasure requests
offer approval. Registration never changes the decision. A successful response such
as `{"status":"pending_validation"}` does not confirm delivery.

Missing configuration returns HTTP 200 with `{"enabled":false}`. A missing request,
wrong organization or missing active DPO returns 404. See [Slack setup](slack-approval.md)
for the signed interaction endpoint and worker.

### Classification

```bash
curl -s -X POST $BASE/requests/1/classification/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: classify:1:18c2f0a1b2" \
  -d '{"type": "erasure", "first_name": "Jane", "last_name": "Doe", "email": "jane@example.com",
       "confidence": 0.93, "third_party": false, "injection_suspected": false,
       "reason": "Explicit erasure request.", "summary": "Customer asks to delete her account."}'
```

`type` is `erasure`, `other_right` or `off_topic`. `confidence` is between 0 and 1.
Response: `{"status": "classified"}`, or `{"status": "not_applicable"}` when `type` is
`off_topic`. Works on a new request (`received`) and on a request waiting for an answer
(`needs_info`), to classify the reply again. Any later status: `409`.

### Occurrences

```bash
curl -s -X POST $BASE/requests/1/occurrences/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: lookup:1:18c2f0a1b2" \
  -d '{"results": [{"system": "hubspot", "object": "contact", "found": 1, "deleted": 0,
       "remaining": 1, "response_sha256": "<sha256 of the raw response>", "error": null}]}'
```

Only on a `classified` request (else `409`; the same results replayed give `200`). The response
gives where the request was routed, with these rules in this order:

1. `needs_review`: `type` is `other_right`, `third_party` or `injection_suspected` is true, or
   `confidence` is below 0.7.
2. `needs_info`: the person is found nowhere, or an identity record is found more than once.
   Identity records are `supabase.customers` and every line of an external CRM (HubSpot,
   Airtable).
3. `pending_validation`: everything else.

A connector result always has this shape (one line per table or object). In find mode,
`deleted = 0` and `remaining = found`. `system` is free text, e.g. `supabase`, `hubspot` or
`airtable`.

### Transition

```bash
curl -s -X POST $BASE/requests/1/transitions/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"to_status": "needs_review", "actor": "agent", "note": "Invalid model output."}'
```

Response: `{"status": "needs_review"}`. A transition the contract does not allow gives `409`.

DPO decisions are made from the dashboard only: Approve (`pending_validation -> approved`),
Reject (`pending_validation` or `needs_review -> rejected`), Confirm
(`needs_review -> pending_validation`), Dismiss (`needs_review -> not_applicable`) and Retry
(`error -> approved`). Through this endpoint they give `409`:
`{"detail": "Transition from pending_validation to approved is a DPO decision: it is made from
the DPO dashboard.", "status": "pending_validation"}`.

To test n8n workflows without the dashboard, set `INTERNAL_API_ALLOW_DPO_TRANSITIONS=True`
(never in production or during the demo), or approve from the command line, which also sends the
`execute-deletion` webhook like the dashboard does:

```bash
uv run python app/manage.py approve 1
```

### Find a request by thread

```bash
curl -s $BASE/requests/by-thread/18c2f0a1b2/ -H "Authorization: Bearer $TOKEN"
```

`{"request_id": 1, "status": "needs_info"}`, or `404` if no request has this thread.

### Requests close to the deadline

```bash
curl -s "$BASE/requests/due-soon/?days=20" -H "Authorization: Bearer $TOKEN"
```

Open requests received at least `days` days ago, nearest deadline first:
`[{"request_id": 1, "organization_slug": "demo-shop", "days_left": 9, "level": "orange"}]`.
`level` is `red` from day 27 after reception, `orange` before.

### Supabase connector

```bash
curl -s -X POST $BASE/connectors/supabase/find/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"request_id": 1, "email": "jane@example.com", "first_name": "Jane", "last_name": "Doe"}'
```

Same body for `connectors/supabase/delete/`. Response: `{"results": [ConnectorResult, ...]}`,
one line per table (`customers`, `orders`, `newsletter_subscriptions`), always in that order.
The search is on the email, case ignored; `first_name` and `last_name` are accepted but not used
(one person can have two records with the same name).

- **find**: `deleted = 0`, `remaining = found`. Reads only.
- **delete**: deletes subscriptions, then orders, then customers, in one transaction, then
  counts again for `remaining`. Several customer records for the email (the duplicate case):
  nothing is deleted, and the `customers` line has an `error`. A replay finds nothing left:
  every count is 0, without error.
- `response_sha256` is the SHA-256 of the row ids found or deleted, never of personal data.

| Case | Answer |
| --- | --- |
| Unknown `request_id` | `404` |
| `delete/` on a request that is not `approved` | `409` `{"detail": ..., "status": "<current>"}` |
| `delete/` with another email than the request's | `409`, nothing deleted |
| Client database not configured or unreachable | `503` (n8n's error output) |

### Proofs

```bash
curl -s -X POST $BASE/requests/1/proofs/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: proofs:1:1" \
  -d '{"attempt": 1, "results": [<all ConnectorResults of the deletion>]}'
```

Only on an `approved` request, with the request's current `attempt` (else `409`; a wrong attempt
also returns the expected one: `{"detail": ..., "attempt": 2}`). One proof is stored per system
and object: counts and `response_sha256` only, never the raw response or the error text.

- Every result has `remaining = 0` and `error = null`: the request moves to `deleted`, then
  `proof_stored`, and gets a certificate:
  `{"status": "proof_stored", "certificate_url": "https://<app>/certificates/<token>/", "certificate_sha256": "..."}`.
- Otherwise (or no result at all): the request moves to `error`, and the DPO can Retry:
  `{"status": "error", "certificate_url": null, "certificate_sha256": null}`.

Replaying the same attempt returns the same answer and stores nothing new.

The certificate holds no personal data: request id, organization slug, attempt, time of
deletion, and per object its counts and response hash. `certificate_sha256` is the SHA-256 of
that content as canonical JSON (sorted keys, no spaces); `proofs.services.build_certificate()`
rebuilds it from the database, so the hash can be checked again later.

### Close

```bash
curl -s -X POST $BASE/requests/1/close/ -H "Authorization: Bearer $TOKEN"
```

Call it after the confirmation mail (`proof_stored`) or the refusal mail (`rejected`) has been
logged through `mails/`. Response: `{"status": "closed"}`. Calling it again on a closed request
returns `200` and changes nothing.

Too early: `409`. A request in another status gets the usual transition error; a request whose
mail is not logged yet gets
`{"detail": "...", "status": "rejected", "missing_mail": "refusal"}`.

Closing, in one transaction:

1. writes the registry entry: email HMAC, request type, systems with a proof, received and
   closed dates, outcome (`deleted` or `rejected`), days to close, certificate hash;
2. anonymizes the request: `sender_email` becomes its HMAC-SHA256 (key `NEMI_HASH_KEY`,
   required when `DEBUG` is off: `migrate` refuses to run without it),
   `first_name`, `last_name`, `raw_text`, `ai_reason`, `decision_reason` and the event notes are
   emptied, `ai_summary` becomes a neutral line, `anonymized_at` is set. The Gmail ids
   (`external_id`, `thread_id`) are kept so that a replayed intake does not create the request
   again;
3. moves the request to `closed`.

After `closed`, no personal data is left in clear. The registry entry keeps no link that
depends on the request: purging requests (demo reset) leaves the registry in place, with
`request` set to null. Delete the organization's `RegistryEntry` rows explicitly to empty it.

## Webhooks (Django → n8n)

The DPO's decisions (`dsr/decisions.py`) call n8n at `{N8N_WEBHOOK_BASE_URL}/webhook/<name>`,
with the header `X-NEMI-Token: <DJANGO_TO_N8N_TOKEN>` and a 10-second timeout.

| Decision | Status change | Webhook and body |
| --- | --- | --- |
| Approve | `pending_validation` → `approved` | `POST /webhook/execute-deletion` `{"request_id": 1, "attempt": 1, ...person}` |
| Retry | `error` → `approved`, `attempt + 1` | `POST /webhook/execute-deletion` `{"request_id": 1, "attempt": 2, ...person}` |
| Reject (reason required) | `pending_validation` or `needs_review` → `rejected` | `POST /webhook/send-refusal` `{"request_id": 1, "reason": "...", ...person}` |
| Confirm | `needs_review` → `pending_validation` | none |
| Dismiss | `needs_review` → `not_applicable` | none |

- `...person` is who the request is about, so n8n can delete the contact and email the
  requester without another call: `"sender_email": "jane@example.com", "first_name": "Jane",
  "last_name": "Doe", "thread_id": "18c2f0a1b2"` (names may be empty). These fields were added
  after the first version: a workflow that reads only `request_id` keeps working.
- These bodies hold personal data. In the n8n workflows that receive them, turn off
  "Save successful production executions" (or prune executions after a day): otherwise the
  names and email stay in n8n's execution history after the request is closed and anonymized.
- **The n8n Webhook nodes must answer immediately** (Respond: *Immediately*), not when the last
  node finishes. Django waits at most 10 seconds and moves the request to `error` on a timeout,
  while the deletion workflow (connectors, `proofs/`, confirmation email) can take longer.
- A webhook is sent only once the decision is committed, and at most once per decision: a
  double click finds the request already moved and does nothing.
- If `execute-deletion` cannot reach n8n, the request moves to `error`, so the DPO sees it and
  can Retry. A failed `send-refusal` is logged and the request stays `rejected`.
- Without `N8N_WEBHOOK_BASE_URL` (local development), nothing is sent and a warning is logged.
