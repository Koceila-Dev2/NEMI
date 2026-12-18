"""One private Slack card per request. Django owns approvals and execution."""

import hashlib
import hmac
import json
import os
import re
import time
from datetime import timedelta
from typing import Any
from urllib.request import Request, urlopen

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework.request import Request as APIRequest
from rest_framework.response import Response
from rest_framework.views import APIView

from api.authentication import IsServiceClient, ServiceTokenAuthentication
from dsr import decisions
from dsr.models import DeletionRequest, RequestType, SlackReview, Status
from dsr.routing import needs_info, needs_review
from organizations.models import Membership

Config = dict[str, str]

ACTION = "nemi_approve_erasure"
# Fixed reason emitted by the n8n intake guard, never displayed verbatim.
ADDRESS_MISMATCH = "Different address: ownership check required"
REVIEW = {Status.PENDING_VALIDATION, Status.NEEDS_REVIEW}


def config() -> Config | None:
    """Load the Slack identity binding or disable the integration if incomplete."""
    keys = ("ORG", "DPO_ID", "USER", "TEAM", "APP", "ORIGIN", "SIGNING_SECRET", "BOT_TOKEN")
    c = {key: os.getenv("NEMI_SLACK_" + key, "").strip() for key in keys}
    if not all(c.values()) or not re.fullmatch(r"https://[A-Za-z0-9.-]+", c["ORIGIN"]):
        return None
    if not c["DPO_ID"].isdigit() or not re.fullmatch("U[A-Z0-9]+", c["USER"]):
        return None
    c["binding"] = hashlib.sha256(json.dumps([c[k] for k in keys[:6]]).encode()).hexdigest()
    return c


def dpo(row: DeletionRequest, c: Config) -> AbstractBaseUser | None:
    """Resolve the active DPO for this request and workspace configuration."""
    m = (
        Membership.objects.select_related("user")
        .filter(
            organization_id=row.organization_id,
            organization__slug=c["ORG"],
            user_id=c["DPO_ID"],
            user__is_active=True,
            role=Membership.Role.DPO,
        )
        .first()
    )
    return m.user if m else None


def eligible(row: DeletionRequest) -> bool:
    """Allow Slack approval only for unambiguous erasure requests awaiting validation."""
    return (
        row.status == Status.PENDING_VALIDATION
        and row.ai_type == RequestType.ERASURE
        and row.ai_reason != ADDRESS_MISMATCH
        and not needs_review(row)
        and bool(row.occurrences)
        and all(r.get("error") is None for r in row.occurrences)
        and not needs_info(row.occurrences)
    )


class RegisterReview(APIView):
    authentication_classes = [ServiceTokenAuthentication]
    permission_classes = [IsServiceClient]

    def post(self, request: APIRequest, pk: int) -> Response:
        """Register at most one card for a request without changing its status."""
        c = config()
        if not c:
            return Response({"enabled": False})
        row = DeletionRequest.objects.filter(pk=pk, organization__slug=c["ORG"]).first()
        if not row or not dpo(row, c):
            return Response(status=404)
        if row.status in REVIEW:
            SlackReview.objects.get_or_create(request=row, defaults={"binding": c["binding"]})
        return Response({"status": row.status})


def signed(request: HttpRequest, c: Config) -> bool:
    """Verify the Slack signature and reject stale requests."""
    ts = request.headers.get("X-Slack-Request-Timestamp", "")
    if not re.fullmatch("[0-9]{10}", ts) or abs(time.time() - int(ts)) > 300:
        return False
    sig = request.headers.get("X-Slack-Signature", "")
    raw = b"v0:" + ts.encode() + b":" + request.body
    digest = hmac.new(c["SIGNING_SECRET"].encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig.encode(), ("v0=" + digest).encode())


@csrf_exempt
@require_POST
def actions(request: HttpRequest) -> HttpResponse:
    """Acknowledge Slack promptly. No network calls in the interaction handler."""
    c = config()
    if not c or not signed(request, c):
        return HttpResponse(status=403)
    try:
        data = json.loads(request.POST["payload"])
        (action,) = data["actions"]
        value = action["value"]
        channel = data["channel"]["id"]
        ts = data["container"]["message_ts"]
        if not (
            data["type"] == "block_actions"
            and action["action_id"] == ACTION
            and action["type"] == "button"
            and data["team"]["id"] == c["TEAM"]
            and data["api_app_id"] == c["APP"]
            and data["user"]["id"] == c["USER"]
            and re.fullmatch(r"D[A-Z0-9]+", channel)
            and re.fullmatch(r"[0-9]+[.][0-9]+", ts)
            and re.fullmatch(r"[1-9][0-9]{0,17}", value)
        ):
            return HttpResponse(status=403)
    except (ValueError, KeyError, TypeError):
        return HttpResponse(status=400)
    card = (
        SlackReview.objects.select_related("request")
        .filter(pk=int(value), message_ts=ts, channel=channel, binding=c["binding"])
        .first()
    )
    if not card or not dpo(card.request, c):
        return HttpResponse(status=403)
    if eligible(card.request):
        SlackReview.objects.filter(pk=card.pk, queued_at=None, approved_at=None).update(
            queued_at=timezone.now()
        )
    return HttpResponse()


@transaction.atomic
def consume(pk: int, c: Config) -> None:
    """Lock the request and apply a fresh Slack decision through the DPO service."""
    row = DeletionRequest.objects.select_for_update().get(pk=pk)
    card = SlackReview.objects.select_for_update().get(pk=pk, binding=c["binding"])
    if not card.queued_at:
        return
    user = dpo(row, c)
    if user and timezone.now() - card.queued_at < timedelta(seconds=60) and eligible(row):
        decision = decisions.approve(row, user)
        if decision.changed:
            card.approved_at = timezone.now()
    card.queued_at = None
    card.save(update_fields=["queued_at", "approved_at"])


def _card_copy(row: DeletionRequest, actionable: bool) -> tuple[str, str]:
    """Use fixed copy only. Never interpolate a model explanation or message."""
    if row.status in REVIEW and not actionable:
        if row.ai_reason == ADDRESS_MISMATCH:
            return (
                "Human review required · Address mismatch",
                "The sender’s email differs from the address in the erasure request.\n"
                "\n*DPO next step*\nVerify the target account and the sender’s authority "
                "before proceeding. Approval is disabled in Slack.",
            )
        if row.ai_injection_suspected:
            reason = "The message may contain instructions intended to bypass safeguards."
        elif row.ai_third_party:
            reason = "The sender may be acting for someone else. Verify their authority."
        elif row.ai_type == RequestType.OTHER_RIGHT:
            reason = "The person may be exercising a different privacy right."
        else:
            reason = "The request or account match needs a manual check."
        return "Human review required", f"{reason}\nReview in NEMI. Slack approval is disabled."
    if actionable:
        count = sum(item["found"] for item in row.occurrences)
        noun = "record" if count == 1 else "records"
        return (
            "Your approval is required",
            f"{count} matching {noun}. Check the request and matches in NEMI.\n"
            "Nothing is deleted until you approve. To refuse, give a reason in NEMI.",
        )
    return {
        Status.APPROVED: ("Approved", "Deletion authorized. Awaiting verification."),
        Status.DELETED: ("Deletion recorded", "Preparing the proof of erasure."),
        Status.PROOF_STORED: ("Proof stored", "Awaiting closure."),
        Status.REJECTED: ("Refused", "The decision is recorded in NEMI."),
        Status.CLOSED: ("Request closed", "See the outcome in the register."),
        Status.ERROR: ("Action required", "Processing failed. Check the timeline in NEMI."),
        Status.NEEDS_INFO: ("More information needed", "Waiting for clarification."),
        Status.NOT_APPLICABLE: ("Out of scope", "No erasure action required."),
    }.get(row.status, ("Processing", "Follow progress in NEMI."))


def message(row: DeletionRequest, c: Config) -> dict[str, Any]:
    """Build the private card without exposing the identity of the requester."""
    actionable = eligible(row)
    title, detail = _card_copy(row, actionable)
    link = f"<{c['ORIGIN']}/requests/{row.pk}/|Open request #{row.pk} in NEMI>"
    due = ""
    if row.status in REVIEW and row.due_at:
        due = f"  ·  Due {timezone.localdate(row.due_at):%d %b %Y}"
    text = f"*{title}*\n{detail}\n\n{link}{due}"
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": text}}]
    if actionable:

        def plain(label: str) -> dict[str, str]:
            return {"type": "plain_text", "text": label}

        blocks.append(
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "action_id": ACTION,
                        "style": "danger",
                        "value": str(row.pk),
                        "text": plain("Approve erasure"),
                        "confirm": {
                            "title": plain(f"Request #{row.pk}"),
                            "text": plain(
                                "I have checked this request and authorize its permanent erasure."
                            ),
                            "confirm": plain("Approve"),
                            "deny": plain("Cancel"),
                            "style": "danger",
                        },
                    }
                ],
            }
        )
    return {"text": text, "blocks": blocks, "unfurl_links": False, "unfurl_media": False}


def slack(method: str, body: dict[str, Any], c: Config) -> dict[str, Any]:
    """Call the Slack Web API without logging the response body."""
    req = Request(
        "https://slack.com/api/" + method,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + c["BOT_TOKEN"],
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    with urlopen(req, timeout=5) as response:
        result = json.load(response)
    if not result.get("ok"):
        raise RuntimeError("Slack delivery failed")
    return result


def sync(pk: int, c: Config) -> None:
    """Process any queued decision and reconcile the original DM with Django."""
    card = SlackReview.objects.select_related("request").get(pk=pk, binding=c["binding"])
    if card.queued_at:
        consume(pk, c)
        card = SlackReview.objects.select_related("request").get(pk=pk)
    row = card.request
    if card.shown == row.status:
        return
    if not card.message_ts and (row.status not in REVIEW or not dpo(row, c)):
        return
    payload = message(row, c)
    if card.message_ts:
        slack("chat.update", dict(payload, channel=card.channel, ts=card.message_ts), c)
    else:
        result = slack("chat.postMessage", dict(payload, channel=c["USER"]), c)
        card.channel, card.message_ts = result["channel"], result["ts"]
    card.shown = row.status
    card.save(update_fields=["channel", "message_ts", "shown"])


urlpatterns = [
    path("api/internal/requests/<int:pk>/slack/", RegisterReview.as_view()),
    path("slack/actions/", actions),
]
