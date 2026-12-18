# Optional Slack approval for a single demo organization

This changes the dashboard-only decision policy. Enable it only with team approval. Django owns the decision. There is one ingestion path, one approval service and one deletion webhook. The Slack bot never receives the sender, mail, raw evidence or a deletion URL.

## Setup

1. Deploy the migration with python app/manage.py migrate. Configure the web service and a single worker from the same commit, pointing to the same PostgreSQL database. Use the same environment variables on both. Run python app/manage.py slack_sync as a separate worker process. Do not start a second replica.
2. Create or reuse an installed Slack bot with chat:write. In Interactivity & Shortcuts point the request URL at https://YOUR-DJANGO-HOST/slack/actions/. Configure the bot and its matching signing secret privately. Avoid reusing a request URL already serving unrelated interactions.
3. Set the following variables in the deployment secret manager. Missing configuration disables new registrations and denies actions. Use the Django user primary key of an active DPO membership in the selected organization.
4. In workflow 01 from PR #56 bind the Django service credential to Register private DPO card in Django. The internal endpoint POST /api/internal/requests/{id}/slack/ accepts an empty JSON object and is idempotent. Verify the registration response before enabling the demo. No Slack token goes into n8n.
5. Keep real erasure disabled during setup. Test on disposable data only. Do not approve on a production organization until the execution webhook and recovery path have been verified.

| Variable | Value |
| --- | --- |
| NEMI_SLACK_ORG | demo-shop |
| NEMI_SLACK_DPO_ID | Django user primary key |
| NEMI_SLACK_USER | authorized Slack member ID beginning with U |
| NEMI_SLACK_TEAM | Slack workspace ID |
| NEMI_SLACK_APP | Slack app ID |
| NEMI_SLACK_ORIGIN | public HTTPS Django origin without a trailing slash |
| NEMI_SLACK_BOT_TOKEN | bot token |
| NEMI_SLACK_SIGNING_SECRET | Slack app signing secret |

## Behaviour and tests

The worker posts one DM with request ID, status and a dashboard link. Only eligible pending_validation cases offer a confirmation button. The DPO must inspect the case first. Other decisions, refusals and retries remain on the dashboard. The interaction endpoint checks the signature, timestamp, actor, app, team, DM and message. A queued click expires after 60 seconds. The worker locks the request and checks the current role and case again before calling the shared approval service. The first committed decision wins. SlackReview.approved_at identifies a Slack decision. The request keeps the deciding user and the standard event trail.

Run uv run pytest app/dsr/test_slack_review.py. In staging try both click orders, a refused request, a replay and worker downtime. Check the original DM loses its button and only one execution starts. Refresh any already-open dashboard page to see the new database state.

The worker checks for changes every three seconds plus processing time. Slack/API outages can delay display, but stale actions are checked against Django. Restart the worker after config changes. Reconcile outstanding cards before changing the identity mapping. A crash between an initial Slack post and saving its timestamp can leave an orphan message. Only the saved message can authorize a click. Monitor worker health and errors. If a click expires, use the dashboard.
