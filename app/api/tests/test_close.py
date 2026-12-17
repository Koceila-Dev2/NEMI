"""POST close/ answers in the contract's format."""

import pytest
from rest_framework.test import APIClient

from dsr.models import DeletionRequest, MailLog, MailType, Status

pytestmark = pytest.mark.django_db


def _close(api: APIClient, request_id: int):
    return api.post(f"/api/internal/requests/{request_id}/close/", {}, format="json")


def _rejected(request: DeletionRequest) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=Status.REJECTED)
    return request


def test_close_and_replay(api: APIClient, deletion_request: DeletionRequest) -> None:
    _rejected(deletion_request)
    MailLog.objects.create(request=deletion_request, mail_type=MailType.REFUSAL)

    first = _close(api, deletion_request.pk)
    replay = _close(api, deletion_request.pk)

    assert first.status_code == 200
    assert first.json() == {"status": "closed"}
    assert "X-NEMI-Stub" not in first
    assert replay.status_code == 200
    assert replay.json() == {"status": "closed"}


def test_close_before_the_mail_gives_409(api: APIClient, deletion_request: DeletionRequest) -> None:
    _rejected(deletion_request)

    response = _close(api, deletion_request.pk)

    assert response.status_code == 409
    assert response.json()["status"] == "rejected"
    assert response.json()["missing_mail"] == "refusal"


def test_close_too_early_gives_409(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = _close(api, deletion_request.pk)

    assert response.status_code == 409
    assert response.json()["status"] == "received"


def test_close_unknown_request_gives_404(api: APIClient) -> None:
    assert _close(api, 999).status_code == 404
