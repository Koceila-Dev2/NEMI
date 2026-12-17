"""POST requests/: intake is idempotent and never creates a duplicate."""

import pytest
from rest_framework.test import APIClient

from api.models import IdempotencyKey
from dsr.models import DeletionRequest, RequestEvent
from organizations.models import Organization

pytestmark = pytest.mark.django_db

URL = "/api/internal/requests/"


def _body(**overrides) -> dict:
    body = {
        "organization_slug": "acme-shop",
        "channel": "email",
        "external_id": "gmail-123",
        "thread_id": "thread-123",
        "sender_email": "jane@example.com",
        "raw_text": "Please delete my data.",
        "received_at": "2026-12-16T09:00:00Z",
    }
    body.update(overrides)
    return body


def _post(api: APIClient, body: dict, key: str | None = "intake:email:gmail-123"):
    headers = {"HTTP_IDEMPOTENCY_KEY": key} if key else {}
    return api.post(URL, body, format="json", **headers)


def test_creates_a_request_with_its_first_event(api: APIClient, organization: Organization) -> None:
    response = _post(api, _body())

    assert response.status_code == 201
    request = DeletionRequest.objects.get(pk=response.json()["request_id"])
    assert response.json() == {"request_id": request.pk, "status": "received"}
    assert request.organization == organization
    assert list(RequestEvent.objects.values_list("from_status", "to_status", "actor")) == [
        ("", "received", "agent")
    ]


def test_replay_with_same_key_returns_the_same_response(
    api: APIClient, organization: Organization
) -> None:
    first = _post(api, _body())
    replay = _post(api, _body())

    assert replay.status_code == 201
    assert replay.json() == first.json()
    assert replay["Idempotent-Replayed"] == "true"
    assert DeletionRequest.objects.count() == 1
    assert RequestEvent.objects.count() == 1


def test_same_message_with_a_new_key_is_not_duplicated(
    api: APIClient, organization: Organization
) -> None:
    first = _post(api, _body(), key="key-1")
    second = _post(api, _body(), key="key-2")

    assert second.status_code == 200
    assert second.json() == first.json()
    assert DeletionRequest.objects.count() == 1
    assert RequestEvent.objects.count() == 1


def test_key_is_required(api: APIClient, organization: Organization) -> None:
    response = _post(api, _body(), key=None)

    assert response.status_code == 400
    assert DeletionRequest.objects.count() == 0


def test_unknown_organization_gives_404(api: APIClient) -> None:
    response = _post(api, _body(organization_slug="nobody"))

    assert response.status_code == 404


def test_invalid_body_gives_400_and_is_not_stored(
    api: APIClient, organization: Organization
) -> None:
    bad = _post(api, _body(sender_email="not-an-email"))
    fixed = _post(api, _body())

    assert bad.status_code == 400
    assert fixed.status_code == 201
    assert IdempotencyKey.objects.count() == 1
