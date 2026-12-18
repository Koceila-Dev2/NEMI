"""Every internal endpoint requires the service token."""

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

ENDPOINTS = [
    ("post", "/api/internal/requests/"),
    ("post", "/api/internal/requests/1/classification/"),
    ("post", "/api/internal/requests/1/occurrences/"),
    ("post", "/api/internal/requests/1/transitions/"),
    ("get", "/api/internal/requests/by-thread/t-1/"),
    ("get", "/api/internal/requests/due-soon/?days=20"),
    ("post", "/api/internal/requests/1/mails/"),
    ("post", "/api/internal/connectors/supabase/find/"),
    ("post", "/api/internal/connectors/supabase/delete/"),
    ("post", "/api/internal/requests/1/proofs/"),
    ("post", "/api/internal/requests/1/close/"),
]


@pytest.mark.parametrize(("method", "url"), ENDPOINTS)
def test_no_token_gives_401(method: str, url: str) -> None:
    response = getattr(APIClient(), method)(url, {}, format="json")

    assert response.status_code == 401


@pytest.mark.parametrize(("method", "url"), ENDPOINTS)
def test_wrong_token_gives_401(method: str, url: str) -> None:
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Bearer wrong-token")

    response = getattr(client, method)(url, {}, format="json")

    assert response.status_code == 401


def test_unconfigured_server_token_rejects_everyone(settings, api: APIClient) -> None:
    settings.N8N_SERVICE_TOKEN = ""

    assert api.get("/api/internal/requests/due-soon/").status_code == 401
