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
    RequestType,
    Status,
)
from dsr.routing import route_after_lookup
from dsr.transitions import is_allowed, is_dpo_decision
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


class TransitionNotAllowed(Exception):
    """The requested status change is not in the contract. The API answers 409."""

    def __init__(self, request_id: int, from_status: str, to_status: str) -> None:
        self.request_id = request_id
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(f"Request #{request_id}: {from_status} -> {to_status} is not allowed.")

    @property
    def detail(self) -> str:
        return f"Transition from {self.from_status} to {self.to_status} is not allowed."


class DpoDecisionRequired(TransitionNotAllowed):
    """The move is a DPO decision: it goes through dsr.decisions, not the internal API."""

    @property
    def detail(self) -> str:
        return (
            f"Transition from {self.from_status} to {self.to_status} is a DPO decision: "
            "it is made from the DPO dashboard."
        )


@transaction.atomic
def transition(
    request: DeletionRequest | int, to_status: str, actor: str, note: str = ""
) -> DeletionRequest:
    """Move a request to `to_status`. The only place where a status changes.

    The row is locked with `select_for_update()`, so two concurrent calls cannot both start
    from the same status. An allowed move updates the status and writes one `RequestEvent`.
    Moving to the status the request already has is a no-op (safe replay): no event.

    Raises `TransitionNotAllowed` for any move missing from the contract's table.
    """
    request_id = request if isinstance(request, int) else request.pk
    locked = DeletionRequest.objects.select_for_update().get(pk=request_id)
    if locked.status == to_status:
        return locked
    if not is_allowed(locked.status, to_status):
        raise TransitionNotAllowed(request_id, locked.status, to_status)

    from_status = locked.status
    locked.status = to_status
    locked.save(update_fields=["status", "updated_at"])
    RequestEvent.objects.create(
        organization_id=locked.organization_id,
        request=locked,
        from_status=from_status,
        to_status=to_status,
        actor=actor,
        note=note,
    )
    return locked


@transaction.atomic
def api_transition(
    request: DeletionRequest | int,
    to_status: str,
    actor: str,
    note: str = "",
    *,
    allow_dpo_decisions: bool = False,
) -> DeletionRequest:
    """`transition()` for the internal API: n8n cannot make a DPO decision.

    Raises `DpoDecisionRequired` for a move of `DPO_TRANSITIONS`, unless
    `allow_dpo_decisions` is set (local development and n8n tests only).
    """
    request_id = request if isinstance(request, int) else request.pk
    locked = DeletionRequest.objects.select_for_update().get(pk=request_id)
    if not allow_dpo_decisions and is_dpo_decision(locked.status, to_status):
        raise DpoDecisionRequired(request_id, locked.status, to_status)
    return transition(locked, to_status, actor, note)


@transaction.atomic
def record_classification(
    request: DeletionRequest | int,
    *,
    type: str,
    confidence: float,
    third_party: bool,
    injection_suspected: bool,
    reason: str = "",
    summary: str = "",
    first_name: str = "",
    last_name: str = "",
    **ignored: object,
) -> DeletionRequest:
    """Store the agent's classification and move the request on.

    received or needs_info -> classified, then classified -> not_applicable if off topic.
    Replaying an off-topic classification on a request already closed as off topic is a no-op.
    """
    request_id = request if isinstance(request, int) else request.pk
    current = DeletionRequest.objects.select_for_update().get(pk=request_id)
    if (
        current.status == Status.NOT_APPLICABLE
        and current.ai_type == RequestType.OFF_TOPIC
        and type == RequestType.OFF_TOPIC
    ):
        return current
    request = transition(request, Status.CLASSIFIED, Actor.AGENT, note="Classified by the agent.")
    request.ai_type = type
    request.ai_confidence = confidence
    request.ai_third_party = third_party
    request.ai_injection_suspected = injection_suspected
    request.ai_reason = reason
    request.ai_summary = summary
    if first_name:
        request.first_name = first_name
    if last_name:
        request.last_name = last_name
    request.save()
    if type == RequestType.OFF_TOPIC:
        request = transition(request, Status.NOT_APPLICABLE, Actor.AGENT, note="Off topic.")
    return request


@transaction.atomic
def record_occurrences(request: DeletionRequest | int, results: list[dict]) -> DeletionRequest:
    """Store what the connectors found and route the request (see dsr.routing)."""
    request_id = request if isinstance(request, int) else request.pk
    request = DeletionRequest.objects.select_for_update().get(pk=request_id)
    if request.status != Status.CLASSIFIED:
        if request.occurrences == results:
            return request  # Same lookup replayed after routing: nothing to do.
        raise TransitionNotAllowed(request.pk, request.status, route_after_lookup(request, results))
    request.occurrences = results
    request.save(update_fields=["occurrences", "updated_at"])
    to_status = route_after_lookup(request, results)
    return transition(request, to_status, Actor.AGENT, note="Routed after lookup.")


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
