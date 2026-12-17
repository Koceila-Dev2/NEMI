"""classification/, occurrences/ and transitions/ drive the real state machine."""

import pytest
from rest_framework.test import APIClient

from dsr.models import DeletionRequest, RequestEvent, Status

pytestmark = pytest.mark.django_db

CLASSIFICATION = {
    "type": "erasure",
    "first_name": "Jane",
    "last_name": "Doe",
    "email": "jane@example.com",
    "confidence": 0.93,
    "third_party": False,
    "injection_suspected": False,
    "reason": "Explicit erasure request.",
    "summary": "Customer asks to delete her account.",
}


def _result(system: str, obj: str, found: int) -> dict:
    return {
        "system": system,
        "object": obj,
        "found": found,
        "deleted": 0,
        "remaining": found,
        "response_sha256": "a" * 64,
        "error": None,
    }


FOUND_ONCE = [_result("supabase", "customers", 1), _result("hubspot", "contact", 1)]


def _post(api: APIClient, request: DeletionRequest, path: str, body: dict, **headers):
    return api.post(f"/api/internal/requests/{request.pk}/{path}", body, format="json", **headers)


def _events(request: DeletionRequest) -> list[tuple[str, str]]:
    return list(
        RequestEvent.objects.filter(request=request).values_list("from_status", "to_status")
    )


def test_full_path_to_pending_validation(api: APIClient, deletion_request: DeletionRequest) -> None:
    classified = _post(api, deletion_request, "classification/", CLASSIFICATION)
    routed = _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE})

    assert classified.json() == {"status": "classified"}
    assert routed.json() == {"status": "pending_validation"}
    assert "X-NEMI-Stub" not in routed
    deletion_request.refresh_from_db()
    assert deletion_request.ai_confidence == 0.93
    assert deletion_request.ai_summary == CLASSIFICATION["summary"]
    assert (deletion_request.first_name, deletion_request.last_name) == ("Jane", "Doe")
    assert deletion_request.occurrences == FOUND_ONCE
    assert _events(deletion_request) == [
        ("received", "classified"),
        ("classified", "pending_validation"),
    ]


def test_off_topic_ends_as_not_applicable(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    body = {**CLASSIFICATION, "type": "off_topic"}

    first = _post(api, deletion_request, "classification/", body)
    replay = _post(api, deletion_request, "classification/", body)

    assert first.json() == replay.json() == {"status": "not_applicable"}
    assert _events(deletion_request) == [
        ("received", "classified"),
        ("classified", "not_applicable"),
    ]


def test_third_party_goes_to_review(api: APIClient, deletion_request: DeletionRequest) -> None:
    _post(api, deletion_request, "classification/", {**CLASSIFICATION, "third_party": True})

    response = _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE})

    assert response.json() == {"status": "needs_review"}


def test_not_found_goes_to_needs_info_and_a_reply_reclassifies(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    _post(api, deletion_request, "classification/", CLASSIFICATION)
    not_found = [_result("supabase", "customers", 0), _result("hubspot", "contact", 0)]

    assert _post(api, deletion_request, "occurrences/", {"results": not_found}).json() == {
        "status": "needs_info"
    }
    assert _post(api, deletion_request, "classification/", CLASSIFICATION).json() == {
        "status": "classified"
    }
    assert _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE}).json() == {
        "status": "pending_validation"
    }


def test_replayed_occurrences_without_key_change_nothing(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    _post(api, deletion_request, "classification/", CLASSIFICATION)
    first = _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE})
    replay = _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE})

    assert first.status_code == replay.status_code == 200
    assert replay.json() == {"status": "pending_validation"}
    assert len(_events(deletion_request)) == 2


def test_replay_with_key_returns_stored_response(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    key = {"HTTP_IDEMPOTENCY_KEY": f"classify:{deletion_request.pk}:msg-1"}
    first = _post(api, deletion_request, "classification/", CLASSIFICATION, **key)
    replay = _post(api, deletion_request, "classification/", CLASSIFICATION, **key)

    assert replay.json() == first.json()
    assert replay["Idempotent-Replayed"] == "true"


def test_occurrences_before_classification_gives_409(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    response = _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE})

    assert response.status_code == 409
    assert response.json()["status"] == "received"
    deletion_request.refresh_from_db()
    assert deletion_request.occurrences == []


def test_classification_after_validation_gives_409(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    _post(api, deletion_request, "classification/", CLASSIFICATION)
    _post(api, deletion_request, "occurrences/", {"results": FOUND_ONCE})

    response = _post(api, deletion_request, "classification/", CLASSIFICATION)

    assert response.status_code == 409
    assert response.json()["status"] == "pending_validation"


def test_unknown_system_is_accepted(api: APIClient, deletion_request: DeletionRequest) -> None:
    _post(api, deletion_request, "classification/", CLASSIFICATION)
    results = [_result("supabase", "customers", 1), _result("airtable", "contacts", 1)]

    response = _post(api, deletion_request, "occurrences/", {"results": results})

    assert response.json() == {"status": "pending_validation"}


def test_transitions_endpoint_moves_the_request(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    body = {"to_status": "classified", "actor": "agent", "note": "manual"}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.json() == {"status": "classified"}
    assert _events(deletion_request) == [("received", "classified")]


def test_transitions_endpoint_gives_409_when_forbidden(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    body = {"to_status": "approved", "actor": "agent", "note": ""}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Transition from received to approved is not allowed.",
        "status": "received",
    }
    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.RECEIVED


def test_transitions_endpoint_same_status_is_a_no_op(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    body = {"to_status": "received", "actor": "agent", "note": ""}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.status_code == 200
    assert _events(deletion_request) == []


@pytest.mark.parametrize("path", ["classification/", "occurrences/", "transitions/"])
def test_unknown_request_gives_404(api: APIClient, path: str) -> None:
    response = api.post(f"/api/internal/requests/999/{path}", {}, format="json")

    assert response.status_code == 404


DPO_DECISIONS = [
    ("needs_review", "pending_validation"),
    ("needs_review", "rejected"),
    ("needs_review", "not_applicable"),
    ("pending_validation", "approved"),
    ("pending_validation", "rejected"),
    ("error", "approved"),
]


def _in(request: DeletionRequest, status: str) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=status)
    return request


@pytest.mark.parametrize(("from_status", "to_status"), DPO_DECISIONS)
def test_transitions_endpoint_refuses_dpo_decisions(
    api: APIClient, deletion_request: DeletionRequest, settings, from_status, to_status
) -> None:
    settings.INTERNAL_API_ALLOW_DPO_TRANSITIONS = False
    _in(deletion_request, from_status)
    body = {"to_status": to_status, "actor": "dpo", "note": ""}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            f"Transition from {from_status} to {to_status} is a DPO decision: "
            "it is made from the DPO dashboard."
        ),
        "status": from_status,
    }
    deletion_request.refresh_from_db()
    assert deletion_request.status == from_status
    assert _events(deletion_request) == []


@pytest.mark.parametrize(("from_status", "to_status"), DPO_DECISIONS)
def test_transitions_endpoint_allows_dpo_decisions_when_enabled(
    api: APIClient, deletion_request: DeletionRequest, settings, from_status, to_status
) -> None:
    settings.INTERNAL_API_ALLOW_DPO_TRANSITIONS = True
    _in(deletion_request, from_status)
    body = {"to_status": to_status, "actor": "dpo", "note": "n8n test"}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.json() == {"status": to_status}


def test_transitions_endpoint_keeps_agent_moves_when_dpo_decisions_are_off(
    api: APIClient, deletion_request: DeletionRequest, settings
) -> None:
    settings.INTERNAL_API_ALLOW_DPO_TRANSITIONS = False
    _in(deletion_request, Status.NEEDS_INFO)
    body = {"to_status": "needs_review", "actor": "agent", "note": "No answer after 25 days."}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.json() == {"status": "needs_review"}
    assert _events(deletion_request) == [("needs_info", "needs_review")]


def test_transitions_endpoint_same_dpo_status_is_still_a_no_op(
    api: APIClient, deletion_request: DeletionRequest, settings
) -> None:
    settings.INTERNAL_API_ALLOW_DPO_TRANSITIONS = False
    _in(deletion_request, Status.APPROVED)
    body = {"to_status": "approved", "actor": "dpo", "note": ""}

    response = _post(api, deletion_request, "transitions/", body)

    assert response.status_code == 200
    assert _events(deletion_request) == []


def test_a_key_reused_on_another_request_is_not_replayed(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    other = DeletionRequest.objects.create(
        organization=deletion_request.organization,
        channel=deletion_request.channel,
        external_id="msg-002",
        sender_email="john@example.com",
        received_at=deletion_request.received_at,
    )
    key = {"HTTP_IDEMPOTENCY_KEY": "classify:same-key"}
    _post(api, deletion_request, "classification/", CLASSIFICATION, **key)
    response = _post(api, other, "classification/", CLASSIFICATION, **key)

    assert "Idempotent-Replayed" not in response
    other.refresh_from_db()
    assert other.status != Status.RECEIVED
