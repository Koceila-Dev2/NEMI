"""T11: a user only ever sees the rows of their own organizations."""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from connectors.models import Connector, System
from dsr.models import DeletionRequest, MailLog, MailType, RequestEvent
from organizations.models import Membership, Organization
from proofs.models import DeletionProof, RegistryEntry

pytestmark = pytest.mark.django_db


def _member(organization: Organization, username: str):
    user = get_user_model().objects.create_user(username, password="x")
    Membership.objects.create(user=user, organization=organization)
    return user


@pytest.fixture
def own_user(organization: Organization):
    return _member(organization, "own")


@pytest.fixture
def other_user(other_organization: Organization):
    return _member(other_organization, "other")


@pytest.fixture
def rows(deletion_request: DeletionRequest) -> DeletionRequest:
    org = deletion_request.organization
    RequestEvent.objects.create(
        organization=org, request=deletion_request, to_status="received", actor="agent"
    )
    MailLog.objects.create(request=deletion_request, mail_type=MailType.ACKNOWLEDGEMENT)
    DeletionProof.objects.create(
        organization=org,
        request=deletion_request,
        attempt=1,
        system=System.SUPABASE,
        object="customers",
        found=1,
        deleted=1,
        remaining=0,
        response_sha256="a" * 64,
    )
    RegistryEntry.objects.create(
        organization=org,
        request=deletion_request,
        email_sha256="b" * 64,
        request_type="erasure",
        received_at=deletion_request.received_at,
        closed_at=deletion_request.received_at,
        outcome="deleted",
        days_to_close=0,
    )
    Connector.objects.create(organization=org, system=System.SUPABASE)
    return deletion_request


MODELS = [DeletionRequest, RequestEvent, MailLog, DeletionProof, RegistryEntry, Connector]


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.__name__)
def test_a_member_sees_the_rows_of_their_organization(rows, own_user, model) -> None:
    assert model.objects.for_user(own_user).count() == 1


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.__name__)
def test_another_organization_sees_nothing(rows, other_user, model) -> None:
    assert model.objects.for_user(other_user).count() == 0


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.__name__)
def test_for_organization(rows, organization, other_organization, model) -> None:
    assert model.objects.for_organization(organization).count() == 1
    assert model.objects.for_organization(other_organization.pk).count() == 0


def test_a_member_of_two_organizations_sees_both(
    deletion_request, organization, other_organization
) -> None:
    user = _member(organization, "both")
    Membership.objects.create(user=user, organization=other_organization)
    DeletionRequest.objects.create(
        organization=other_organization,
        channel="email",
        external_id="msg-other",
        sender_email="john@example.com",
        received_at=deletion_request.received_at,
    )

    assert DeletionRequest.objects.for_user(user).count() == 2


def test_inactive_or_anonymous_users_see_nothing(rows, own_user) -> None:
    from django.contrib.auth.models import AnonymousUser

    own_user.is_active = False
    assert DeletionRequest.objects.for_user(own_user).count() == 0
    assert DeletionRequest.objects.for_user(AnonymousUser()).count() == 0


@pytest.mark.urls("organizations.tests.urls")
def test_a_page_of_another_organization_is_a_404(rows, own_user, other_user) -> None:
    client = Client()
    client.force_login(other_user)

    assert client.get(f"/requests/{rows.pk}/").status_code == 404


@pytest.mark.urls("organizations.tests.urls")
def test_a_member_opens_their_page(rows, own_user) -> None:
    client = Client()
    client.force_login(own_user)

    response = client.get(f"/requests/{rows.pk}/")

    assert response.status_code == 200
    assert response.json() == {"id": rows.pk, "status": "received"}


@pytest.mark.urls("organizations.tests.urls")
def test_an_anonymous_visitor_is_sent_to_login(rows) -> None:
    response = Client().get(f"/requests/{rows.pk}/")

    assert response.status_code == 302
