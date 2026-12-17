"""GET by-thread/ and due-soon/."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from dsr.models import DeletionRequest, Status

pytestmark = pytest.mark.django_db


def test_by_thread_finds_the_request(api: APIClient, deletion_request: DeletionRequest) -> None:
    response = api.get("/api/internal/requests/by-thread/thread-001/")

    assert response.json() == {"request_id": deletion_request.pk, "status": "received"}


def test_by_thread_unknown_gives_404(api: APIClient) -> None:
    assert api.get("/api/internal/requests/by-thread/nope/").status_code == 404


def _aged(request: DeletionRequest, days: int) -> DeletionRequest:
    request.received_at = timezone.now() - timedelta(days=days, hours=1)
    request.due_at = request.received_at + timedelta(days=30)
    request.save()
    return request


def test_due_soon_levels(api: APIClient, deletion_request: DeletionRequest) -> None:
    _aged(deletion_request, days=21)

    response = api.get("/api/internal/requests/due-soon/?days=20")

    assert response.json() == [
        {
            "request_id": deletion_request.pk,
            "organization_slug": "acme-shop",
            "days_left": 8,
            "level": "orange",
        }
    ]


def test_due_soon_red_from_day_27(api: APIClient, deletion_request: DeletionRequest) -> None:
    _aged(deletion_request, days=28)

    [item] = api.get("/api/internal/requests/due-soon/?days=20").json()

    assert item["level"] == "red"


def test_due_soon_ignores_young_and_closed_requests(
    api: APIClient, deletion_request: DeletionRequest
) -> None:
    assert api.get("/api/internal/requests/due-soon/?days=20").json() == []

    _aged(deletion_request, days=25)
    deletion_request.status = Status.CLOSED
    deletion_request.save()

    assert api.get("/api/internal/requests/due-soon/?days=20").json() == []


def test_due_soon_rejects_bad_days(api: APIClient) -> None:
    assert api.get("/api/internal/requests/due-soon/?days=abc").status_code == 400
