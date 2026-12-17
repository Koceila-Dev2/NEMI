"""Storage for idempotent replays of the internal API."""

from django.db import models


class IdempotencyKey(models.Model):
    """Response already sent for an `Idempotency-Key` on an endpoint, returned again on replay."""

    key = models.CharField(max_length=255)
    endpoint = models.CharField(max_length=255)
    response_status = models.PositiveSmallIntegerField()
    response_body = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["key", "endpoint"], name="unique_key_per_endpoint"),
        ]

    def __str__(self) -> str:
        return f"{self.endpoint} [{self.key}]"
