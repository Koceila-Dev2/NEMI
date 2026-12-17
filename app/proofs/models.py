"""Proofs of deletion and the processing registry. No personal data is stored here."""

from django.db import models

from connectors.models import System
from dsr.models import DeletionRequest, RequestType
from organizations.models import Organization
from organizations.scoping import OrganizationQuerySet


class DeletionProof(models.Model):
    """Result of one deletion on one object of one system, for one attempt.

    The raw connector response is never stored: only its SHA-256 hash.
    """

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="deletion_proofs"
    )
    request = models.ForeignKey(DeletionRequest, on_delete=models.CASCADE, related_name="proofs")
    attempt = models.PositiveIntegerField()
    system = models.CharField(max_length=20, choices=System.choices)
    object = models.CharField(max_length=100, help_text="Table or object type, e.g. customers.")
    found = models.PositiveIntegerField()
    deleted = models.PositiveIntegerField()
    remaining = models.PositiveIntegerField()
    response_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OrganizationQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "system", "object", "attempt"],
                name="unique_proof_per_object_and_attempt",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.system}.{self.object} attempt {self.attempt}: {self.remaining} remaining"


class RegistryEntry(models.Model):
    """Line of the processing registry, written once when a request is closed."""

    class Outcome(models.TextChoices):
        DELETED = "deleted", "Deleted"
        REJECTED = "rejected", "Rejected"

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="registry_entries"
    )
    # SET_NULL: the registry line outlives the request when requests are purged.
    request = models.OneToOneField(
        DeletionRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="registry_entry",
    )
    email_sha256 = models.CharField(max_length=64)
    request_type = models.CharField(max_length=20, choices=RequestType.choices)
    systems = models.JSONField(default=list, blank=True)
    received_at = models.DateTimeField()
    closed_at = models.DateTimeField()
    outcome = models.CharField(max_length=20, choices=Outcome.choices)
    days_to_close = models.PositiveIntegerField()
    certificate_sha256 = models.CharField(max_length=64, blank=True)

    objects = OrganizationQuerySet.as_manager()

    class Meta:
        ordering = ["-closed_at"]
        verbose_name_plural = "registry entries"

    def __str__(self) -> str:
        return f"Registry entry for request #{self.request_id} ({self.outcome})"
