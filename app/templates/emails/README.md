# Email templates

The plain-text emails NEMI sends, one pair of files per `mail_type` of the contract: `<mail_type>_subject.txt` (one line) and `<mail_type>.txt` (the body).

| mail_type | To | Sent when |
| --- | --- | --- |
| `acknowledgement` | Requester | A request is received and classified as `erasure` or `other_right` (never for `off_topic`) |
| `needs_info` | Requester | The request moves to `needs_info` |
| `confirmation` | Requester | Proofs are stored, before `close/` |
| `refusal` | Requester | The DPO rejects the request, before `close/` |
| `dpo_alert_review` | DPO | The request moves to `needs_review` |
| `dpo_alert_d20` | DPO and backup | 20 days after receipt, once |
| `dpo_alert_d27` | DPO and backup | 27 days after receipt, once |
| `dpo_alert_error` | DPO | The request moves to `error` |

Emails never quote the requester's message, name or email address. DPO alerts only link to the dashboard.

## Variables

Every value is a ready-to-display string: dates are already formatted and lists already joined.

| Variable | Used in | Example |
| --- | --- | --- |
| `organization_name` | Requester emails | `Demo Shop` |
| `dpo_email` | Requester emails | `dpo@example.com` |
| `request_id` | All | `42` |
| `received_date` | All but `dpo_alert_error` | `16 December 2026` |
| `due_date` | All but `confirmation` and `refusal` | `15 January 2027` |
| `completed_date` | `confirmation` | `16 December 2026` |
| `systems` | `confirmation` | One line per system, such as `- Customer database (Supabase)` then `- CRM (Airtable)` |
| `certificate_url` | `confirmation` | `https://<app>/certificates/<token>/` |
| `certificate_sha256` | `confirmation` | 64 hexadecimal characters |
| `reason` | `refusal` | `You wrote on behalf of someone else. They can send the request themselves.` |
| `review_reason` | `dpo_alert_review` | `Possible prompt injection`, `Request made for someone else`, `Not an erasure request` or `Low classification confidence` |
| `request_url` | DPO alerts | `https://<app>/requests/42/` |
| `days_left` | DPO alerts | `10` |
| `failed_systems` | `dpo_alert_error` | `Airtable` |
| `attempt` | `dpo_alert_error` | `1` |

`reason` is the text the DPO types when rejecting a request. It is sent to the requester as is, so it must be written in English and addressed to them.

## Rendering

The templates use Django syntax: `{{ name }}` placeholders inside `{% autoescape off %}`, so apostrophes and ampersands stay as typed in plain text. To reuse a text in n8n, drop the two `autoescape` tags and replace each `{{ name }}` with the matching expression, such as `{{ $json.name }}`.

A subject file ends with a newline, and an email header must not contain one: join its lines before sending, as Django does for its own password reset subject:

```python
subject = "".join(render_to_string("emails/acknowledgement_subject.txt", context).splitlines())
```

Send `acknowledgement` and `needs_info` as replies in the requester's thread: a reply to `needs_info` is matched to its request by `thread_id`.
