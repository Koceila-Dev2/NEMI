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

`POST requests/` requires an `Idempotency-Key` header (missing: `400`). The first successful
response is stored for that key, and a replay with the same key returns it again, with the
header `Idempotent-Replayed: true`, without doing anything. Errors are not stored: fix the body
and retry with the same key.

| Call | Idempotency-Key |
| --- | --- |
| `POST requests/` | `intake:{channel}:{external_id}` |
| `POST classification/` | `classify:{request_id}:{message_id}` |
| `POST occurrences/` | `lookup:{request_id}:{message_id}` |
| `POST proofs/` | `proofs:{request_id}:{attempt}` |

`POST mails/` and `POST close/` are idempotent by construction and need no key.

## Status of each endpoint

Endpoints marked **stub** check the body and answer in the contract's format, but change
nothing yet. Their responses carry `X-NEMI-Stub: true`. They become real without any change to
their request or response format.

| Endpoint | State |
| --- | --- |
| `POST requests/` | real |
| `POST requests/{id}/mails/` | real |
| `GET requests/by-thread/{thread_id}/` | real |
| `GET requests/due-soon/?days=20` | real |
| `POST requests/{id}/classification/` | stub (always `classified`) |
| `POST requests/{id}/occurrences/` | stub (always `pending_validation`) |
| `POST requests/{id}/transitions/` | stub (echoes `to_status`, never 409 yet) |
| `POST connectors/supabase/find/` | stub (1 row in each of the 3 tables) |
| `POST connectors/supabase/delete/` | stub (deletes 1 row in each of the 3 tables) |
| `POST requests/{id}/proofs/` | stub (`proof_stored`, or `error` if a result failed) |
| `POST requests/{id}/close/` | stub (always `closed`) |

Unknown request id: `404`. Invalid body: `400` with the field errors.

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
Response: `{"status": "classified"}`.

### Occurrences

```bash
curl -s -X POST $BASE/requests/1/occurrences/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: lookup:1:18c2f0a1b2" \
  -d '{"results": [{"system": "hubspot", "object": "contact", "found": 1, "deleted": 0,
       "remaining": 1, "response_sha256": "<sha256 of the raw response>", "error": null}]}'
```

Response: `{"status": "pending_validation"}`.

A connector result always has this shape (one line per table or object). In find mode,
`deleted = 0` and `remaining = found`. `system` is `supabase` or `hubspot`.

### Transition

```bash
curl -s -X POST $BASE/requests/1/transitions/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"to_status": "needs_review", "actor": "agent", "note": "Invalid model output."}'
```

Response: `{"status": "needs_review"}`. Once real, a forbidden transition gives `409`.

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
one line per table (`customers`, `orders`, `newsletter_subscriptions`).

### Proofs

```bash
curl -s -X POST $BASE/requests/1/proofs/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: proofs:1:1" \
  -d '{"attempt": 1, "results": [<all ConnectorResults of the deletion>]}'
```

`{"status": "proof_stored", "certificate_url": "...", "certificate_sha256": "..."}`, or
`{"status": "error", "certificate_url": null, "certificate_sha256": null}` if a result has
`remaining > 0` or an `error`.

### Close

```bash
curl -s -X POST $BASE/requests/1/close/ -H "Authorization: Bearer $TOKEN"
```

Response: `{"status": "closed"}`. Calling it again on a closed request returns `200`.
