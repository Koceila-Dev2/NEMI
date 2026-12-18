"""Constraints of deletion requests, events and mail logs."""

from datetime import UTC, datetime

import pytest
from django.db import IntegrityError

from dsr.models import Channel, DeletionRequest, MailLog, MailType, Status
from organizations.models import Organization

pytestmark = pytest.mark.django_db


def test_due_at_defaults_to_received_at_plus_deadline(deletion_request: DeletionRequest) -> None:
    assert deletion_request.due_at == datetime(2026, 12, 31, 9, 0, tzinfo=UTC)
    assert deletion_request.status == Status.RECEIVED


def test_due_at_follows_the_organization_deadline(organization: Organization) -> None:
    organization.deadline_days = 10
    organization.save()

    request = DeletionRequest.objects.create(
        organization=organization,
        channel=Channel.FORM,
        external_id="form-1",
        sender_email="john@example.com",
        received_at=datetime(2026, 12, 1, tzinfo=UTC),
    )

    assert request.due_at == datetime(2026, 12, 11, tzinfo=UTC)


def test_same_message_cannot_create_two_requests(deletion_request: DeletionRequest) -> None:
    with pytest.raises(IntegrityError):
        DeletionRequest.objects.create(
            organization=deletion_request.organization,
            channel=deletion_request.channel,
            external_id=deletion_request.external_id,
            sender_email="jane@example.com",
            received_at=deletion_request.received_at,
        )


def test_same_message_id_is_allowed_in_another_organization(
    deletion_request: DeletionRequest, other_organization: Organization
) -> None:
    DeletionRequest.objects.create(
        organization=other_organization,
        channel=deletion_request.channel,
        external_id=deletion_request.external_id,
        sender_email="jane@example.com",
        received_at=deletion_request.received_at,
    )

    assert DeletionRequest.objects.filter(external_id=deletion_request.external_id).count() == 2


def test_a_mail_type_is_logged_once_per_request(deletion_request: DeletionRequest) -> None:
    MailLog.objects.create(request=deletion_request, mail_type=MailType.ACKNOWLEDGEMENT)

    with pytest.raises(IntegrityError):
        MailLog.objects.create(request=deletion_request, mail_type=MailType.ACKNOWLEDGEMENT)


def test_final_statuses(deletion_request: DeletionRequest) -> None:
    assert not deletion_request.is_final
    deletion_request.status = Status.CLOSED
    assert deletion_request.is_final
