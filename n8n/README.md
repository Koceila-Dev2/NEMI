# NEMI workflows

These are inactive n8n drafts for review. Import JSON files individually. They contain no credential bindings, pinned mail, execution history or deployment identifiers. Reconnect credentials on a test instance before use.

| File | Purpose |
| --- | --- |
| 00 | Offline routing checks with synthetic input |
| 01 | Gmail intake, Groq classification, Django registration, Supabase and Airtable checks, neutral receipt |
| 02 | Approved erasure callback, source checks, evidence and confirmation. Deletion disabled |
| 03 | Refusal callback and email after checking the recorded decision |
| 04 | Deadline alerts. Both officer email addresses are required before reserving alerts |

## Django setup

- Follow [the API contract](../docs/api.md). Replace django.example.com with the Django host in 01 through 04. Intake sends organization_slug demo-shop and channel email.
- Configure Django HTTP nodes with a dedicated credential sending Authorization as Bearer followed by the N8N_SERVICE_TOKEN value. Keep secrets in the n8n credential store. Use a separate header credential for Groq.
- In Railway set N8N_WEBHOOK_BASE_URL to the n8n origin without a trailing slash. Webhooks 02 and 03 require Header Auth with X-NEMI-Token matching DJANGO_TO_N8N_TOKEN. Production paths are POST /webhook/execute-deletion and POST /webhook/send-refusal. An immediate webhook response only acknowledges receipt.
- Configure SET_AIRTABLE_BASE_ID, SET_AIRTABLE_TABLE_ID and both addresses in 04. Keep older standalone prototypes inactive.
- Keep deletion disabled. Verify the decision, thread, account ownership, approved source IDs, retries, evidence and mail reservations against staging before enabling writes. A different target address requires manual verification. Do not enable erasure for such cases without binding the verified target to the recorded decision.

## Optional Slack approval

01 calls POST /api/internal/requests/{id}/slack/ with an empty JSON object for pending_validation and needs_review. Use the same Django service credential on the new HTTP node. A failure leaves the request available in the dashboard. This call registers a private card and cannot approve a request.

Requires the companion Django change in [PR #59](https://github.com/Koceila-Dev2/NEMI/pull/59), migration, Slack app and sync worker. Only the mapped DPO can confirm an eligible erasure. Review cases stay on the site. Dashboard and Slack approvals use dsr.decisions.approve and the same 02 webhook. Django updates the original message when the status changes. No Slack credentials are needed in n8n. Check the Django deployment guide in docs/slack-approval.md.

## AI and data handling

01 targets openai/gpt-oss-120b on GroqCloud using the standard chat completions endpoint. This configuration does not establish EU-only inference. [Groq's FAQ](https://trust.groq.com/faq) states that customer data is not used to train models for Groq's own purposes. This is separate from retention. [Data controls](https://console.groq.com/docs/your-data) must be verified for the deployed organization. Do not claim zero retention or EU hosting based on these exports.

## Acceptance checks still required

Use synthetic mail only. Check cases 06, 07 and 08 for erasure, 17 and 18 for off-topic mail and 19 for access review against [expected.csv](../tests/mails/expected.csv). Confirm no duplicate receipt on replay. Reject invalid callback tokens and stale decisions. Simulate a connector failure and check that no success email is sent. Review evidence before testing a disposable record.

The fixtures and JSON structure were checked locally. Live Groq classification and Django callbacks have not been validated end to end.

## Airtable deletion limits

A zero match count confirms removal from the active Contacts table only. Airtable retains deleted records in [in-base trash for seven days](https://support.airtable.com/articles/3982973603-creating-and-managing-data-retention-policies-in-airtable). Do not promise immediate irreversible erasure. Django result lines use system `airtable` and object `contacts`.
