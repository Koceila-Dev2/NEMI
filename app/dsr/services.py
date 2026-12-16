"""Business services for deletion requests (intake, mails, deadlines)."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from dsr.models import (
    FINAL_STATUSES,
    Actor,
    DeletionRequest,
    MailLog,
    RequestEvent,
    Status,
)
from organizations.models import Organization

ORANGE_ALERT_DAY = 20
RED_ALERT_DAY = 27


@transaction.atomic
def register_request(
    *,
    organization: Organization,
    channel: str,
    external_id: str,
    thread_id: str,
    sender_email: str,
    raw_text: str,
    received_at: datetime,
) -> tuple[DeletionRequest, bool]:
    """Create a request once per (organization, channel, external_id).

    Returns the request and whether it was created. A new request gets its first event.
    """
    request, created = DeletionRequest.objects.get_or_create(
        organization=organization,
        channel=channel,
        external_id=external_id,
        defaults={
            "thread_id": thread_id,
            "sender_email": sender_email,
            "raw_text": raw_text,
            "received_at": received_at,
        },
    )
    if created:
        RequestEvent.objects.create(
            organization=organization,
            request=request,
            from_status="",
            to_status=Status.RECEIVED,
            actor=Actor.AGENT,
            note=f"Received via {channel}.",
        )
    return request, created


def claim_mail(request: DeletionRequest, mail_type: str) -> bool:
    """Record a mail before it is sent. Returns True only the first time for this type."""
    _, created = MailLog.objects.get_or_create(request=request, mail_type=mail_type)
    return created


@dataclass(frozen=True)
class DueSoon:
    request: DeletionRequest
    days_left: int
    level: str


def requests_due_soon(*, min_age_days: int, now: datetime | None = None) -> list[DueSoon]:
    """Open requests received at least `min_age_days` ago, oldest deadline first.

    Level is `red` from day 27 after reception, `orange` before.
    """
    now = now or timezone.now()
    cutoff = now - timedelta(days=min_age_days)
    candidates = (
        DeletionRequest.objects.exclude(status__in=FINAL_STATUSES)
        .filter(received_at__lte=cutoff)
        .select_related("organization")
        .order_by("due_at")
    )
    due = []
    for request in candidates:
        age_days = (now - request.received_at).days
        level = "red" if age_days >= RED_ALERT_DAY else "orange"
        due.append(DueSoon(request=request, days_left=(request.due_at - now).days, level=level))
    return due
