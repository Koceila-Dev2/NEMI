"""Constraints of organizations, memberships and connectors."""

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from connectors.models import Connector, System
from organizations.models import Membership, Organization

pytestmark = pytest.mark.django_db


def test_a_user_joins_an_organization_once(organization: Organization) -> None:
    user = get_user_model().objects.create_user("dpo", password="x")
    Membership.objects.create(user=user, organization=organization)

    with pytest.raises(IntegrityError):
        Membership.objects.create(user=user, organization=organization)


def test_one_connector_per_system_and_organization(organization: Organization) -> None:
    Connector.objects.create(organization=organization, system=System.HUBSPOT)

    with pytest.raises(IntegrityError):
        Connector.objects.create(organization=organization, system=System.HUBSPOT)
