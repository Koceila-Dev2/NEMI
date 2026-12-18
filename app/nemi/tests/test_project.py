"""Smoke tests for the project skeleton."""

from django.core.management import call_command
from django.test import Client
from django.urls import reverse


def test_system_check_passes() -> None:
    call_command("check", fail_level="WARNING")


def test_healthz_returns_ok(client: Client) -> None:
    response = client.get(reverse("healthz"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_healthz_rejects_post(client: Client) -> None:
    response = client.post(reverse("healthz"))

    assert response.status_code == 405
