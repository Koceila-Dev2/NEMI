"""DPO decisions: Approve, Reject, Confirm, Dismiss and Retry.

Each decision locks the request and checks its status first. A second click finds the request
already moved and does nothing, so n8n is called at most once per decision. Webhooks are sent
only after the decision is committed.
"""

import logging
from dataclasses import dataclass

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction
from django.utils import timezone

from dsr import webhooks
from dsr.models import Actor, DeletionRequest, Status
from dsr.services import TransitionNotAllowed, transition

logger = logging.getLogger(__name__)


class ReasonRequired(ValueError):
    """A rejection must say why: the reason goes into the refusal email."""


@dataclass(frozen=True)
class Decision:
    request: DeletionRequest
    changed: bool  # False when the request was already decided (double click).


def _decide(
    request: DeletionRequest | int,
    *,
    allowed_from: set[str],
    to_status: str,
    user: AbstractBaseUser | None,
    note: str,
    reason: str = "",
    new_attempt: bool = False,
) -> Decision:
    request_id = request if isinstance(request, int) else request.pk
    locked = DeletionRequest.objects.select_for_update().get(pk=request_id)
    if locked.status == to_status:
        return Decision(locked, changed=False)
    if locked.status not in allowed_from:
        raise TransitionNotAllowed(request_id, locked.status, to_status)

    locked.decided_by = user
    locked.decided_at = timezone.now()
    locked.decision_reason = reason
    if new_attempt:
        locked.attempt += 1
    locked.save(
        update_fields=["decided_by", "decided_at", "decision_reason", "attempt", "updated_at"]
    )
    return Decision(transition(locked, to_status, Actor.DPO, note=note), changed=True)


def _execute_deletion_after_commit(request: DeletionRequest) -> None:
    request_id, attempt, who = request.pk, request.attempt, webhooks.person(request)

    def send() -> None:
        try:
            webhooks.execute_deletion(request_id, attempt, who=who)
        except webhooks.WebhookError:
            # Make the failure visible: the DPO sees the error and can Retry.
            try:
                transition(request_id, Status.ERROR, Actor.SYSTEM, "Execution webhook failed.")
            except TransitionNotAllowed:
                pass  # n8n already moved the request on.

    transaction.on_commit(send)


@transaction.atomic
def approve(request: DeletionRequest | int, user: AbstractBaseUser | None) -> Decision:
    """pending_validation -> approved, then n8n executes the deletion."""
    decision = _decide(
        request,
        allowed_from={Status.PENDING_VALIDATION},
        to_status=Status.APPROVED,
        user=user,
        note="Approved by the DPO.",
    )
    if decision.changed:
        _execute_deletion_after_commit(decision.request)
    return decision


@transaction.atomic
def retry(request: DeletionRequest | int, user: AbstractBaseUser | None) -> Decision:
    """error -> approved with a new attempt, then n8n executes the deletion again."""
    decision = _decide(
        request,
        allowed_from={Status.ERROR},
        to_status=Status.APPROVED,
        user=user,
        note="Retried by the DPO.",
        new_attempt=True,
    )
    if decision.changed:
        _execute_deletion_after_commit(decision.request)
    return decision


@transaction.atomic
def reject(request: DeletionRequest | int, user: AbstractBaseUser | None, reason: str) -> Decision:
    """pending_validation or needs_review -> rejected, then n8n sends the refusal email."""
    reason = (reason or "").strip()
    if not reason:
        raise ReasonRequired("A reason is required to reject a request.")
    decision = _decide(
        request,
        allowed_from={Status.PENDING_VALIDATION, Status.NEEDS_REVIEW},
        to_status=Status.REJECTED,
        user=user,
        note="Rejected by the DPO.",
        reason=reason,
    )
    if decision.changed:
        request_id, who = decision.request.pk, webhooks.person(decision.request)

        def send() -> None:
            try:
                webhooks.send_refusal(request_id, reason, who=who)
            except webhooks.WebhookError:
                # rejected can only move to closed: the failure is logged by the webhook module.
                logger.error("Refusal webhook failed for request %s", request_id)

        transaction.on_commit(send)
    return decision


@transaction.atomic
def confirm(request: DeletionRequest | int, user: AbstractBaseUser | None) -> Decision:
    """needs_review -> pending_validation: the DPO confirms it is a valid erasure request."""
    return _decide(
        request,
        allowed_from={Status.NEEDS_REVIEW},
        to_status=Status.PENDING_VALIDATION,
        user=user,
        note="Confirmed by the DPO.",
    )


@transaction.atomic
def dismiss(request: DeletionRequest | int, user: AbstractBaseUser | None) -> Decision:
    """needs_review -> not_applicable: the DPO decides it is not an erasure request."""
    return _decide(
        request,
        allowed_from={Status.NEEDS_REVIEW},
        to_status=Status.NOT_APPLICABLE,
        user=user,
        note="Dismissed by the DPO.",
    )
