"""Systems of the client that NEMI searches and erases."""

from django.db import models

from organizations.models import Organization
from organizations.scoping import OrganizationQuerySet


class System(models.TextChoices):
    GMAIL = "gmail", "Gmail"
    SUPABASE = "supabase", "Supabase"
    HUBSPOT = "hubspot", "HubSpot"
    AIRTABLE = "airtable", "Airtable"


class Connector(models.Model):
    """A client system connected to NEMI. Holds no secret: only a reference to one."""

    class Mode(models.TextChoices):
        REAL = "real", "Real"
        SIMULATED = "simulated", "Simulated"

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="connectors"
    )
    system = models.CharField(max_length=20, choices=System.choices)
    enabled = models.BooleanField(default=False)
    mode = models.CharField(max_length=20, choices=Mode.choices, default=Mode.REAL)
    config = models.JSONField(default=dict, blank=True, help_text="Non-secret settings only.")
    credential_ref = models.CharField(
        max_length=200, blank=True, help_text="Name of the secret (env var or n8n credential)."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationQuerySet.as_manager()

    class Meta:
        ordering = ["organization", "system"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "system"], name="unique_connector_per_system"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.get_system_display()} for {self.organization}"
