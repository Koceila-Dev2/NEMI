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
LOOKUP = {"request_id": 1, "email": "jane@example.com", "first_name": "Jane", "last_name": "Doe"}


@pytest.mark.parametrize(
    ("path", "body", "expected"),
    [
        ("classification/", CLASSIFICATION, {"status": "classified"}),
        ("occurrences/", {"results": [RESULT]}, {"status": "pending_validation"}),
        (
            "transitions/",
            {"to_status": "needs_review", "actor": "agent", "note": ""},
            {"status": "needs_review"},
        ),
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


def test_proofs_stub(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = api.post(
        f"/api/internal/requests/{deletion_request.pk}/proofs/",
        {"attempt": 1, "results": [RESULT]},
        format="json",
    )

    body = response.json()
    assert body["status"] == "proof_stored"
    assert len(body["certificate_sha256"]) == 64
    assert body["certificate_url"].startswith("http")


def test_proofs_stub_reports_a_failure(api: APIClient, deletion_request: DeletionRequest) -> None:
    failed = {**RESULT, "deleted": 0, "remaining": 1, "error": "timeout"}

    response = api.post(
        f"/api/internal/requests/{deletion_request.pk}/proofs/",
        {"attempt": 1, "results": [failed]},
        format="json",
    )

    assert response.json()["status"] == "error"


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
        f"/api/internal/requests/{deletion_request.pk}/classification/",
        {"type": "nonsense"},
        format="json",
    )

    assert response.status_code == 400


def test_stub_on_unknown_request_gives_404(api: APIClient) -> None:
    response = api.post("/api/internal/requests/999/close/", {}, format="json")

    assert response.status_code == 404
