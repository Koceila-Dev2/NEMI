"""Fixtures for the internal API."""

import pytest
from rest_framework.test import APIClient

TOKEN = "test-service-token"


@pytest.fixture(autouse=True)
def service_token(settings) -> str:
    settings.N8N_SERVICE_TOKEN = TOKEN
    return TOKEN


@pytest.fixture
def api() -> APIClient:
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
    return client
