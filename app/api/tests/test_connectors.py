"""connectors/supabase/find/ and delete/: request checks, DPO guard and 503."""

import pytest
from rest_framework.test import APIClient

from connectors import supabase
from dsr.models import DeletionRequest, Status

pytestmark = pytest.mark.django_db

RESULTS = [
    {
        "system": "supabase",
        "object": name,
        "found": 1,
        "deleted": 1,
        "remaining": 0,
        "response_sha256": "a" * 64,
        "error": None,
    }
    for name in ("customers", "orders", "newsletter_subscriptions")
]


@pytest.fixture
def calls(monkeypatch) -> list[tuple[str, str]]:
    seen: list[tuple[str, str]] = []
    monkeypatch.setattr(supabase, "find", lambda email: seen.append(("find", email)) or RESULTS)
    monkeypatch.setattr(supabase, "delete", lambda email: seen.append(("delete", email)) or RESULTS)
    return seen


def _body(request: DeletionRequest, email: str | None = None) -> dict:
    return {
        "request_id": request.pk,
        "email": email or request.sender_email,
        "first_name": "",
        "last_name": "",
    }


def _post(api: APIClient, action: str, body: dict):
    return api.post(f"/api/internal/connectors/supabase/{action}/", body, format="json")


def _set_status(request: DeletionRequest, status: str) -> None:
    DeletionRequest.objects.filter(pk=request.pk).update(status=status)


def test_find_returns_the_connector_results(
    api: APIClient, deletion_request: DeletionRequest, calls: list
) -> None:
    response = _post(api, "find", _body(deletion_request))

    assert response.status_code == 200
    assert response.json() == {"results": RESULTS}
    assert "X-NEMI-Stub" not in response
    assert calls == [("find", deletion_request.sender_email)]


def test_delete_on_an_approved_request(
    api: APIClient, deletion_request: DeletionRequest, calls: list
) -> None:
    _set_status(deletion_request, Status.APPROVED)

    response = _post(api, "delete", _body(deletion_request, deletion_request.sender_email.upper()))

    assert response.status_code == 200
    assert response.json() == {"results": RESULTS}
    assert calls == [("delete", deletion_request.sender_email.upper())]


@pytest.mark.parametrize(
    "status",
    [
        Status.RECEIVED,
        Status.PENDING_VALIDATION,
        Status.NEEDS_REVIEW,
        Status.REJECTED,
        Status.ERROR,
    ],
)
def test_delete_needs_an_approved_request(
    api: APIClient, deletion_request: DeletionRequest, calls: list, status: str
) -> None:
    _set_status(deletion_request, status)

    response = _post(api, "delete", _body(deletion_request))

    assert response.status_code == 409
    assert response.json()["status"] == status
    assert calls == []


def test_delete_refuses_another_email(
    api: APIClient, deletion_request: DeletionRequest, calls: list
) -> None:
    _set_status(deletion_request, Status.APPROVED)

    response = _post(api, "delete", _body(deletion_request, "someone.else@example.com"))

    assert response.status_code == 409
    assert calls == []


@pytest.mark.parametrize("action", ["find", "delete"])
def test_unknown_request_gives_404(api: APIClient, calls: list, action: str) -> None:
    body = {"request_id": 999, "email": "a@example.com"}

    assert _post(api, action, body).status_code == 404
    assert calls == []


@pytest.mark.parametrize("action", ["find", "delete"])
def test_unreachable_database_gives_503(
    api: APIClient, deletion_request: DeletionRequest, settings, action: str
) -> None:
    _set_status(deletion_request, Status.APPROVED)
    settings.CLIENT_DEMO_DATABASE_URL = ""

    response = _post(api, action, _body(deletion_request))

    assert response.status_code == 503
    assert "CLIENT_DEMO" not in response.json()["detail"]
