"""Stubs answer in the contract's format, flagged with X-NEMI-Stub, and change nothing."""

import pytest
from rest_framework.test import APIClient

from dsr.models import DeletionRequest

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
LOOKUP = {"request_id": 1, "email": "jane@example.com", "first_name": "Jane", "last_name": "Doe"}


@pytest.mark.parametrize(
    ("path", "body", "expected"),
    [
        ("close/", {}, {"status": "closed"}),
    ],
)
def test_request_stubs(
    api: APIClient, deletion_request: DeletionRequest, path: str, body: dict, expected: dict
) -> None:
    response = api.post(f"/api/internal/requests/{deletion_request.pk}/{path}", body, format="json")

    assert response.status_code == 200
    assert response.json() == expected
    assert response["X-NEMI-Stub"] == "true"
    deletion_request.refresh_from_db()
    assert deletion_request.status == "received"


@pytest.mark.parametrize(("action", "deleted", "remaining"), [("find", 0, 1), ("delete", 1, 0)])
def test_supabase_connector_stubs(
    api: APIClient, action: str, deleted: int, remaining: int
) -> None:
    response = api.post(f"/api/internal/connectors/supabase/{action}/", LOOKUP, format="json")

    results = response.json()["results"]
    assert [r["object"] for r in results] == ["customers", "orders", "newsletter_subscriptions"]
    assert all(r["deleted"] == deleted and r["remaining"] == remaining for r in results)


def test_stub_validates_its_body(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = api.post(
        "/api/internal/connectors/supabase/find/", {"request_id": 1, "email": "nope"}, format="json"
    )

    assert response.status_code == 400


def test_stub_on_unknown_request_gives_404(api: APIClient) -> None:
    response = api.post("/api/internal/requests/999/close/", {}, format="json")

    assert response.status_code == 404
