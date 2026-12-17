"""Proofs are stored per system and object, and only a full deletion earns a certificate."""

import pytest

from dsr.models import DeletionRequest, RequestEvent, Status
from dsr.services import TransitionNotAllowed
from proofs.models import DeletionProof
from proofs.services import (
    AttemptMismatch,
    build_certificate,
    certificate_sha256,
    record_proofs,
)

pytestmark = pytest.mark.django_db


def _result(obj: str, remaining: int = 0, error: str | None = None, system="supabase") -> dict:
    return {
        "system": system,
        "object": obj,
        "found": max(1, remaining),
        "deleted": max(1, remaining) - remaining,
        "remaining": remaining,
        "response_sha256": f"{obj[0]}" * 64,
        "error": error,
    }


ALL_DELETED = [
    _result("customers"),
    _result("orders"),
    _result("newsletter_subscriptions"),
    _result("contacts", system="airtable"),
]


def _approved(request: DeletionRequest, attempt: int = 1) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=Status.APPROVED, attempt=attempt)
    request.refresh_from_db()
    return request


def _events(request: DeletionRequest) -> list[tuple[str, str]]:
    return list(
        RequestEvent.objects.filter(request=request).values_list("from_status", "to_status")
    )


def test_full_deletion_stores_proofs_and_a_certificate(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)

    outcome = record_proofs(deletion_request, 1, ALL_DELETED)

    request = outcome.request
    assert outcome.stored
    assert request.status == Status.PROOF_STORED
    assert len(request.certificate_token) >= 40
    assert len(request.certificate_sha256) == 64
    assert DeletionProof.objects.filter(request=request, attempt=1).count() == 4
    assert _events(request) == [("approved", "deleted"), ("deleted", "proof_stored")]


def test_certificate_hash_can_be_recomputed(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)
    request = record_proofs(deletion_request, 1, ALL_DELETED).request

    certificate = build_certificate(request)

    assert certificate_sha256(certificate) == request.certificate_sha256
    assert certificate["request_id"] == request.pk
    assert certificate["organization"] == "acme-shop"
    assert certificate["deleted_at"] is not None
    assert [(p["system"], p["object"]) for p in certificate["proofs"]] == [
        ("airtable", "contacts"),
        ("supabase", "customers"),
        ("supabase", "newsletter_subscriptions"),
        ("supabase", "orders"),
    ]


def test_no_personal_data_in_proofs_or_certificate(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)
    failed = [*ALL_DELETED[:3], _result("contacts", remaining=1, error="jane@example.com locked")]
    record_proofs(deletion_request, 1, failed)
    _approved(deletion_request, attempt=2)
    request = record_proofs(deletion_request, 2, ALL_DELETED).request

    stored = repr(list(DeletionProof.objects.values())) + repr(build_certificate(request))

    for personal in ("jane@example.com", "Jane", "Doe", "Please delete"):
        assert personal not in stored


@pytest.mark.parametrize(
    "bad",
    [_result("orders", remaining=2), _result("orders", error="timeout")],
    ids=["remaining", "error"],
)
def test_a_failure_moves_to_error_without_certificate(
    deletion_request: DeletionRequest, bad: dict
) -> None:
    _approved(deletion_request)

    outcome = record_proofs(deletion_request, 1, [_result("customers"), bad])

    assert not outcome.stored
    assert outcome.request.status == Status.ERROR
    assert outcome.request.certificate_token is None
    assert DeletionProof.objects.filter(request=deletion_request).count() == 2


def test_no_results_is_a_failure(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)

    assert record_proofs(deletion_request, 1, []).request.status == Status.ERROR


def test_replay_of_a_success_changes_nothing(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)
    first = record_proofs(deletion_request, 1, ALL_DELETED).request

    again = record_proofs(deletion_request, 1, ALL_DELETED).request

    assert again.certificate_sha256 == first.certificate_sha256
    assert again.certificate_token == first.certificate_token
    assert DeletionProof.objects.count() == 4
    assert len(_events(again)) == 2


def test_replay_of_a_failure_changes_nothing(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)
    failed = [_result("customers", remaining=1)]
    record_proofs(deletion_request, 1, failed)

    again = record_proofs(deletion_request, 1, failed).request

    assert again.status == Status.ERROR
    assert len(_events(again)) == 1


def test_retry_after_a_failure_gets_its_own_proofs(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)
    record_proofs(deletion_request, 1, [_result("customers", remaining=1)])
    _approved(deletion_request, attempt=2)

    request = record_proofs(deletion_request, 2, ALL_DELETED).request

    assert request.status == Status.PROOF_STORED
    assert DeletionProof.objects.filter(attempt=1).count() == 1
    assert DeletionProof.objects.filter(attempt=2).count() == 4
    assert [p["object"] for p in build_certificate(request)["proofs"]][0] == "contacts"


@pytest.mark.parametrize(
    "status", [Status.RECEIVED, Status.PENDING_VALIDATION, Status.REJECTED, Status.DELETED]
)
def test_proofs_need_an_approved_request(deletion_request: DeletionRequest, status: str) -> None:
    DeletionRequest.objects.filter(pk=deletion_request.pk).update(status=status)

    with pytest.raises(TransitionNotAllowed):
        record_proofs(deletion_request, 1, ALL_DELETED)

    assert not DeletionProof.objects.exists()


def test_proofs_for_another_attempt_are_refused(deletion_request: DeletionRequest) -> None:
    _approved(deletion_request, attempt=2)

    with pytest.raises(AttemptMismatch):
        record_proofs(deletion_request, 1, ALL_DELETED)

    assert not DeletionProof.objects.exists()
