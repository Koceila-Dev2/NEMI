"""Shared fixtures."""

from datetime import UTC, datetime

import pytest

from dsr.models import Channel, DeletionRequest
from organizations.models import Organization


@pytest.fixture
def organization() -> Organization:
    return Organization.objects.create(
        name="Acme Shop", slug="acme-shop", dpo_email="dpo@acme.example"
    )


@pytest.fixture
def other_organization() -> Organization:
    return Organization.objects.create(
        name="Other Shop", slug="other-shop", dpo_email="dpo@other.example"
    )


@pytest.fixture
def deletion_request(organization: Organization) -> DeletionRequest:
    return DeletionRequest.objects.create(
        organization=organization,
        channel=Channel.EMAIL,
        external_id="msg-001",
        thread_id="thread-001",
        sender_email="jane@example.com",
        received_at=datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
    )
