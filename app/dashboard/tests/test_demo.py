"""Showcase data of the demo organization (seed_demo)."""

from collections import Counter

import pytest
from django.core.management import call_command

from dashboard import demo
from dsr.models import DeletionRequest, RequestEvent, Status
from organizations.models import Membership, Organization
from proofs.models import RegistryEntry
from proofs.services import build_certificate, certificate_sha256

pytestmark = pytest.mark.django_db


@pytest.fixture
def webhooks(monkeypatch):
    """Records every webhook the seed would send: there must be none."""
    sent = []
    monkeypatch.setattr("dsr.webhooks.post_webhook", lambda name, payload: sent.append(name))
    return sent


def _statuses() -> Counter:
    return Counter(DeletionRequest.objects.values_list("status", flat=True))


def test_seed_creates_requests_in_every_state(webhooks) -> None:
    call_command("seed_demo")

    assert _statuses() == Counter(
        {
            Status.PENDING_VALIDATION: 3,
            Status.NEEDS_REVIEW: 2,
            Status.NEEDS_INFO: 1,
            Status.CLOSED: 4,
        }
    )
    assert webhooks == []
    organization = Organization.objects.get(slug=demo.DEMO_SLUG)
    enabled = set(organization.connectors.filter(enabled=True).values_list("system", flat=True))
    assert enabled == {"gmail", "supabase", "airtable"}


def test_seed_can_be_replayed(webhooks) -> None:
    call_command("seed_demo")
    first = (_statuses(), RequestEvent.objects.count(), RegistryEntry.objects.count())

    call_command("seed_demo")

    assert (_statuses(), RequestEvent.objects.count(), RegistryEntry.objects.count()) == first


def test_closed_showcase_requests_hold_no_personal_data(webhooks) -> None:
    call_command("seed_demo")

    for request in DeletionRequest.objects.filter(status=Status.CLOSED):
        assert "@" not in request.sender_email
        assert request.first_name == request.last_name == request.raw_text == ""
        assert request.anonymized_at is not None


def test_dates_look_like_weeks_of_activity(webhooks) -> None:
    call_command("seed_demo")

    oldest = DeletionRequest.objects.order_by("received_at").first()
    entry = RegistryEntry.objects.get(request=oldest)
    assert entry.days_to_close == 1
    events = list(oldest.events.order_by("created_at"))
    assert events[0].created_at >= oldest.received_at
    assert events[-1].created_at == entry.closed_at
    # The certificate is hashed again after the dates moved.
    assert oldest.certificate_sha256 == certificate_sha256(build_certificate(oldest))
    assert entry.certificate_sha256 == oldest.certificate_sha256


def test_dpo_option_gives_access_without_a_password(webhooks, django_user_model) -> None:
    call_command("seed_demo", dpo="DPO@Example.com")

    user = django_user_model.objects.get(username="dpo@example.com")
    assert not user.has_usable_password()
    assert Membership.objects.filter(user=user, organization__slug=demo.DEMO_SLUG).exists()
    assert DeletionRequest.objects.filter(decided_by=user).count() == 4


def test_clear_removes_only_showcase_requests(webhooks) -> None:
    call_command("seed_demo")
    organization = Organization.objects.get(slug=demo.DEMO_SLUG)
    real = DeletionRequest.objects.create(
        organization=organization,
        channel="email",
        external_id="18c2f0a1b2",
        sender_email="someone@example.com",
        received_at=organization.created_at,
    )

    call_command("seed_demo", clear=True)

    assert list(DeletionRequest.objects.all()) == [real]
    assert RegistryEntry.objects.count() == 0
