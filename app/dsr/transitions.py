"""Allowed status changes of a deletion request (docs/contract.md, section 4.1)."""

from dsr.models import Status

ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    Status.RECEIVED: frozenset({Status.CLASSIFIED}),
    Status.CLASSIFIED: frozenset(
        {
            Status.NOT_APPLICABLE,
            Status.NEEDS_REVIEW,
            Status.NEEDS_INFO,
            Status.PENDING_VALIDATION,
        }
    ),
    Status.NEEDS_INFO: frozenset({Status.CLASSIFIED, Status.NEEDS_REVIEW}),
    Status.NEEDS_REVIEW: frozenset(
        {Status.PENDING_VALIDATION, Status.REJECTED, Status.NOT_APPLICABLE}
    ),
    Status.PENDING_VALIDATION: frozenset({Status.APPROVED, Status.REJECTED}),
    Status.APPROVED: frozenset({Status.DELETED, Status.ERROR}),
    Status.DELETED: frozenset({Status.PROOF_STORED}),
    Status.ERROR: frozenset({Status.APPROVED}),
    Status.PROOF_STORED: frozenset({Status.CLOSED}),
    Status.REJECTED: frozenset({Status.CLOSED}),
    Status.CLOSED: frozenset(),
    Status.NOT_APPLICABLE: frozenset(),
}


# Moves that only a DPO decision makes (dsr.decisions): Approve, Reject, Confirm, Dismiss
# and Retry. The internal API refuses them unless INTERNAL_API_ALLOW_DPO_TRANSITIONS is set.
DPO_TRANSITIONS: frozenset[tuple[str, str]] = frozenset(
    {
        (Status.NEEDS_REVIEW, Status.PENDING_VALIDATION),
        (Status.NEEDS_REVIEW, Status.REJECTED),
        (Status.NEEDS_REVIEW, Status.NOT_APPLICABLE),
        (Status.PENDING_VALIDATION, Status.APPROVED),
        (Status.PENDING_VALIDATION, Status.REJECTED),
        (Status.ERROR, Status.APPROVED),
    }
)


def is_allowed(from_status: str, to_status: str) -> bool:
    """True if the contract allows moving from `from_status` to `to_status`."""
    return to_status in ALLOWED_TRANSITIONS.get(from_status, frozenset())


def is_dpo_decision(from_status: str, to_status: str) -> bool:
    """True if moving from `from_status` to `to_status` is a DPO decision."""
    return (from_status, to_status) in DPO_TRANSITIONS
