"""POST mails/: a mail type is granted once per request."""

import pytest
from rest_framework.test import APIClient

from dsr.models import DeletionRequest

pytestmark = pytest.mark.django_db


def _url(request: DeletionRequest) -> str:
    return f"/api/internal/requests/{request.pk}/mails/"


def test_first_call_says_send_then_never_again(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    first = api.post(_url(deletion_request), {"mail_type": "acknowledgement"}, format="json")
    second = api.post(_url(deletion_request), {"mail_type": "acknowledgement"}, format="json")

    assert (first.status_code, first.json()) == (201, {"send": True})
    assert (second.status_code, second.json()) == (200, {"send": False})


def test_each_mail_type_is_independent(api: APIClient, deletion_request: DeletionRequest) -> None:
    api.post(_url(deletion_request), {"mail_type": "acknowledgement"}, format="json")
    response = api.post(_url(deletion_request), {"mail_type": "confirmation"}, format="json")

    assert response.json() == {"send": True}


def test_unknown_mail_type_gives_400(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = api.post(_url(deletion_request), {"mail_type": "spam"}, format="json")

    assert response.status_code == 400


def test_unknown_request_gives_404(api: APIClient) -> None:
    response = api.post(
        "/api/internal/requests/999/mails/", {"mail_type": "refusal"}, format="json"
    )

    assert response.status_code == 404
