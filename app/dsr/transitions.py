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


def is_allowed(from_status: str, to_status: str) -> bool:
    """True if the contract allows moving from `from_status` to `to_status`."""
    return to_status in ALLOWED_TRANSITIONS.get(from_status, frozenset())
