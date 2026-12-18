"""Deletion requests, their event history and the mails sent about them."""

from datetime import timedelta

from django.conf import settings
from django.db import models

from organizations.models import Organization
from organizations.scoping import OrganizationQuerySet, RequestOrganizationQuerySet


class Status(models.TextChoices):
    """Lifecycle of a deletion request. Allowed moves live in the transition service."""

    RECEIVED = "received", "Received"
    CLASSIFIED = "classified", "Classified"
    NOT_APPLICABLE = "not_applicable", "Not applicable"
    NEEDS_REVIEW = "needs_review", "Needs review"
    NEEDS_INFO = "needs_info", "Needs info"
    PENDING_VALIDATION = "pending_validation", "Pending validation"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    DELETED = "deleted", "Deleted"
    ERROR = "error", "Error"
    PROOF_STORED = "proof_stored", "Proof stored"
    CLOSED = "closed", "Closed"


FINAL_STATUSES = frozenset({Status.CLOSED, Status.NOT_APPLICABLE})


class Channel(models.TextChoices):
    EMAIL = "email", "Email"
    FORM = "form", "Form"


class RequestType(models.TextChoices):
    """Type of request, as classified by the agent."""

    ERASURE = "erasure", "Erasure"
    OTHER_RIGHT = "other_right", "Other right"
    OFF_TOPIC = "off_topic", "Off topic"


class Actor(models.TextChoices):
    AGENT = "agent", "Agent"
    DPO = "dpo", "DPO"
    SYSTEM = "system", "System"


class MailType(models.TextChoices):
    ACKNOWLEDGEMENT = "acknowledgement", "Acknowledgement"
    NEEDS_INFO = "needs_info", "Needs info"
    CONFIRMATION = "confirmation", "Confirmation"
    REFUSAL = "refusal", "Refusal"
    DPO_ALERT_REVIEW = "dpo_alert_review", "DPO alert: review"
    DPO_ALERT_D20 = "dpo_alert_d20", "DPO alert: day 20"
    DPO_ALERT_D27 = "dpo_alert_d27", "DPO alert: day 27"
    DPO_ALERT_ERROR = "dpo_alert_error", "DPO alert: error"


class DeletionRequest(models.Model):
    """An erasure request (GDPR article 17) received for an organization.

    At closure (`proofs.services.close_request`), `sender_email` becomes its HMAC, names and
    free texts are emptied, `ai_summary` becomes a neutral line, and `anonymized_at` is set.
    """

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="deletion_requests"
    )
    channel = models.CharField(max_length=20, choices=Channel.choices)
    external_id = models.CharField(max_length=255, help_text="Gmail message id or form id.")
    thread_id = models.CharField(max_length=255, blank=True)

    sender_email = models.CharField(max_length=254)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    raw_text = models.TextField(blank=True)

    ai_type = models.CharField(max_length=20, choices=RequestType.choices, blank=True)
    ai_confidence = models.FloatField(null=True, blank=True)
    ai_third_party = models.BooleanField(default=False)
    ai_injection_suspected = models.BooleanField(default=False)
    ai_reason = models.TextField(blank=True)
    ai_summary = models.TextField(blank=True)

    occurrences = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RECEIVED)

    received_at = models.DateTimeField()
    due_at = models.DateTimeField(blank=True, help_text="Defaults to received_at + deadline.")

    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_requests",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_reason = models.TextField(blank=True)
    attempt = models.PositiveIntegerField(default=1)

    certificate_token = models.CharField(max_length=64, null=True, blank=True, unique=True)
    certificate_sha256 = models.CharField(max_length=64, blank=True)
    anonymized_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationQuerySet.as_manager()

    class Meta:
        ordering = ["-received_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "channel", "external_id"],
                name="unique_request_per_channel_message",
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "status"], name="dsr_org_status_idx"),
            models.Index(fields=["thread_id"], name="dsr_thread_idx"),
            models.Index(fields=["due_at"], name="dsr_due_at_idx"),
        ]

    def __str__(self) -> str:
        return f"Request #{self.pk} ({self.status})"

    def save(self, *args, **kwargs) -> None:
        if self.due_at is None and self.received_at is not None:
            self.due_at = self.received_at + timedelta(days=self.organization.deadline_days)
        super().save(*args, **kwargs)

    @property
    def is_final(self) -> bool:
        return self.status in FINAL_STATUSES


class RequestEvent(models.Model):
    """One status change of a request. Written by the transition service only."""

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="request_events"
    )
    request = models.ForeignKey(DeletionRequest, on_delete=models.CASCADE, related_name="events")
    from_status = models.CharField(max_length=20, choices=Status.choices, blank=True)
    to_status = models.CharField(max_length=20, choices=Status.choices)
    actor = models.CharField(max_length=10, choices=Actor.choices)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OrganizationQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self) -> str:
        return f"{self.from_status or '-'} -> {self.to_status} by {self.actor}"


class MailLog(models.Model):
    """Records that a mail of a given type was sent for a request, at most once."""

    request = models.ForeignKey(DeletionRequest, on_delete=models.CASCADE, related_name="mails")
    mail_type = models.CharField(max_length=30, choices=MailType.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = RequestOrganizationQuerySet.as_manager()

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "mail_type"], name="unique_mail_type_per_request"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.mail_type} for request #{self.request_id}"


class SlackReview(models.Model):
    """Single DM and durable action queue for a request. Contains no mail content."""

    request = models.OneToOneField(DeletionRequest, primary_key=True, on_delete=models.CASCADE)
    binding = models.CharField(max_length=64)
    channel = models.CharField(max_length=32, blank=True)
    message_ts = models.CharField(max_length=32, blank=True)
    shown = models.CharField(max_length=32, blank=True)
    queued_at = models.DateTimeField(null=True)
    approved_at = models.DateTimeField(null=True)
    objects = RequestOrganizationQuerySet.as_manager()

    def __str__(self) -> str:
        return f"Slack review for request #{self.request_id}"
