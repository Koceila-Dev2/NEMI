"""Proofs and register (J14), compliance counter (J16) and CSV export (J15)."""

import csv
import io

import pytest
from django.urls import reverse

from dashboard import demo
from organizations.models import Membership, Organization
from proofs.models import RegistryEntry

pytestmark = pytest.mark.django_db


@pytest.fixture
def demo_shop(monkeypatch, dpo) -> Organization:
    monkeypatch.setattr("dsr.webhooks.post_webhook", lambda name, payload: None)
    organization = demo.ensure_organization()
    Membership.objects.create(user=dpo, organization=organization)
    demo.seed_showcase(organization)
    return organization


@pytest.fixture
def other_entry(demo_shop) -> RegistryEntry:
    """A registry entry of another organization, never shown to the test DPO."""
    other = Organization.objects.create(name="Other", slug="other", dpo_email="o@example.org")
    entry = RegistryEntry.objects.get(request__external_id=f"{demo.SHOWCASE_PREFIX}08")
    return RegistryEntry.objects.create(
        organization=other,
        request=None,
        email_sha256="f" * 64,
        request_type=entry.request_type,
        systems=entry.systems,
        received_at=entry.received_at,
        closed_at=entry.closed_at,
        outcome=entry.outcome,
        days_to_close=3,
    )


def test_register_lists_answered_requests_with_counters(dpo_client, demo_shop) -> None:
    html = dpo_client.get(reverse("dashboard:registry")).content.decode()

    assert "4 requests answered" in html
    assert "100% within the legal deadline" in html
    assert "≈ 2.4 h saved" in html and "Estimate" in html
    assert html.count(">View<") == 3  # three deletions, one refusal without certificate
    assert "No deletion" in html
    assert "@example.com" not in html


def test_register_shows_only_the_users_organizations(dpo_client, other_entry) -> None:
    html = dpo_client.get(reverse("dashboard:registry")).content.decode()

    assert "ffffffffff" not in html
    assert "4 requests answered" in html


def test_export_is_a_csv_without_personal_data(dpo_client, demo_shop, other_entry) -> None:
    response = dpo_client.get(reverse("dashboard:registry-export"))

    assert response["Content-Type"] == "text/csv; charset=utf-8"
    assert "attachment" in response["Content-Disposition"]
    rows = list(csv.DictReader(io.StringIO(response.content.decode())))
    assert len(rows) == 4
    assert {row["outcome"] for row in rows} == {"deleted", "rejected"}
    assert all("@" not in value for row in rows for value in row.values())
    deleted = [row for row in rows if row["outcome"] == "deleted"]
    assert all(
        row["certificate_url"].startswith("http://testserver/certificates/") for row in deleted
    )
    assert all(len(row["email_sha256"]) == 64 for row in rows)


def test_register_needs_a_login(client) -> None:
    assert client.get(reverse("dashboard:registry")).status_code == 302
    assert client.get(reverse("dashboard:registry-export")).status_code == 302


def test_empty_register(dpo_client) -> None:
    html = dpo_client.get(reverse("dashboard:registry")).content.decode()

    assert "No request answered yet" in html
    assert "Export the register" not in html
