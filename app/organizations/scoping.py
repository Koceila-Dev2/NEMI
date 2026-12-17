"""Organization isolation: every query a user can trigger is filtered by their organizations.

Models that belong to an organization use `OrganizationQuerySet` as their manager, so a view
reads `Model.objects.for_user(request.user)`, never `Model.objects.all()`. Views get it for free
with `OrganizationScopedMixin`: an object of another organization is a 404, not a 403, so its
existence is not revealed. The internal API is not concerned: n8n serves every organization
with the service token.
"""

from typing import Any

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import models

from organizations.models import Membership, Organization


def organization_ids(user: Any) -> models.QuerySet:
    """Ids of the organizations the user belongs to. None for an anonymous or inactive user."""
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return Membership.objects.none().values("organization_id")
    return Membership.objects.filter(user=user).values("organization_id")


class OrganizationQuerySet(models.QuerySet):
    """QuerySet of a model linked to an organization through `organization_field`."""

    organization_field = "organization"

    def for_organization(self, organization: Organization | int) -> "OrganizationQuerySet":
        organization_id = getattr(organization, "pk", organization)
        return self.filter(**{f"{self.organization_field}_id": organization_id})

    def for_user(self, user: Any) -> "OrganizationQuerySet":
        return self.filter(**{f"{self.organization_field}_id__in": organization_ids(user)})


class RequestOrganizationQuerySet(OrganizationQuerySet):
    """For models that reach their organization through their deletion request."""

    organization_field = "request__organization"


class OrganizationScopedMixin(LoginRequiredMixin):
    """Class-based view mixin: `get_queryset()` holds only the user's organizations' rows.

    Set `model` on the view. Detail views built on it answer 404 for another organization.
    """

    model: type[models.Model]

    def get_queryset(self) -> OrganizationQuerySet:
        return self.model.objects.for_user(self.request.user)
