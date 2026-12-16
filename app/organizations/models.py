"""Tenants (client companies) and the users who belong to them."""

from django.conf import settings
from django.db import models


class Organization(models.Model):
    """A client company whose erasure requests NEMI handles."""

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=100, unique=True)
    dpo_email = models.EmailField()
    backup_email = models.EmailField(blank=True)
    deadline_days = models.PositiveSmallIntegerField(default=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Membership(models.Model):
    """Links a user to an organization with a role."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        DPO = "dpo", "DPO"
        VIEWER = "viewer", "Viewer"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.DPO)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "organization"], name="unique_membership_per_organization"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} @ {self.organization} ({self.role})"
