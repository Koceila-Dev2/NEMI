"""Where a classified request goes once its occurrences are known (contract, section 4.1)."""

from collections.abc import Iterable, Mapping
from typing import Any

from dsr.models import DeletionRequest, RequestType, Status

REVIEW_CONFIDENCE_THRESHOLD = 0.7

# The identity record of a person in the client's main database. In an external CRM
# (HubSpot, Airtable...), every result line is the contact record itself.
SUPABASE_IDENTITY_OBJECT = ("supabase", "customers")


def is_identity_result(result: Mapping[str, Any]) -> bool:
    """True if this connector result is about the person's identity record."""
    system, obj = result["system"], result["object"]
    return (system, obj) == SUPABASE_IDENTITY_OBJECT or system != "supabase"


def needs_review(request: DeletionRequest) -> bool:
    """The DPO must look first: another right, a third party, an injection or low confidence."""
    return (
        request.ai_type == RequestType.OTHER_RIGHT
        or request.ai_third_party
        or request.ai_injection_suspected
        or request.ai_confidence is None
        or request.ai_confidence < REVIEW_CONFIDENCE_THRESHOLD
    )


def needs_info(results: Iterable[Mapping[str, Any]]) -> bool:
    """Person not found anywhere, or found more than once (possible homonym)."""
    identity = [r for r in results if is_identity_result(r)]
    not_found = not any(r["found"] for r in identity)
    duplicate = any(r["found"] > 1 for r in identity)
    return not_found or duplicate


def route_after_lookup(request: DeletionRequest, results: Iterable[Mapping[str, Any]]) -> str:
    """Status a classified request moves to after the lookup. Rules apply in this order."""
    results = list(results)
    if needs_review(request):
        return Status.NEEDS_REVIEW
    if needs_info(results):
        return Status.NEEDS_INFO
    return Status.PENDING_VALIDATION
