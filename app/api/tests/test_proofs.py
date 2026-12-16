"""POST proofs/ answers in the contract's format."""

import pytest
from rest_framework.test import APIClient

from dsr.models import DeletionRequest, Status

pytestmark = pytest.mark.django_db

RESULT = {
    "system": "supabase",
    "object": "customers",
    "found": 1,
    "deleted": 1,
    "remaining": 0,
    "response_sha256": "a" * 64,
    "error": None,
}


def _approved(request: DeletionRequest) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=Status.APPROVED)
    return request


def _post(api: APIClient, request: DeletionRequest, body: dict, **headers):
    return api.post(f"/api/internal/requests/{request.pk}/proofs/", body, format="json", **headers)


def test_success_returns_certificate(api: APIClient, deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)

    response = _post(api, deletion_request, {"attempt": 1, "results": [RESULT]})

    body = response.json()
    deletion_request.refresh_from_db()
    assert response.status_code == 200
    assert "X-NEMI-Stub" not in response
    assert body == {
        "status": "proof_stored",
        "certificate_url": (
            f"http://testserver/certificates/{deletion_request.certificate_token}/"
        ),
        "certificate_sha256": deletion_request.certificate_sha256,
    }


def test_failure_returns_error_without_certificate(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    _approved(deletion_request)
    failed = {**RESULT, "deleted": 0, "remaining": 1, "error": "timeout"}

    response = _post(api, deletion_request, {"attempt": 1, "results": [failed]})

    assert response.json() == {
        "status": "error",
        "certificate_url": None,
        "certificate_sha256": None,
    }


def test_replay_returns_the_same_answer(api: APIClient, deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)
    body = {"attempt": 1, "results": [RESULT]}

    first = _post(api, deletion_request, body)
    without_key = _post(api, deletion_request, body)
    key = {"HTTP_IDEMPOTENCY_KEY": f"proofs:{deletion_request.pk}:1"}
    with_key = _post(api, deletion_request, body, **key)
    with_key_again = _post(api, deletion_request, body, **key)

    assert first.json() == without_key.json() == with_key.json() == with_key_again.json()
    assert with_key_again["Idempotent-Replayed"] == "true"


def test_not_approved_gives_409(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = _post(api, deletion_request, {"attempt": 1, "results": [RESULT]})

    assert response.status_code == 409
    assert response.json()["status"] == "received"


def test_wrong_attempt_gives_409(api: APIClient, deletion_request: DeletionRequest) -> None:
    _approved(deletion_request)

    response = _post(api, deletion_request, {"attempt": 3, "results": [RESULT]})

    assert response.status_code == 409
    assert response.json()["attempt"] == 1


def test_invalid_body_gives_400(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = _post(api, deletion_request, {"attempt": 0, "results": [RESULT]})

    assert response.status_code == 400
