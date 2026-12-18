"""System check: the key that hashes emails in the registry must be set in production."""

from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, Warning, register


@register()
def check_hash_key(app_configs: Any = None, **kwargs: Any) -> list[CheckMessage]:
    """Error without NEMI_HASH_KEY when DEBUG is off, so `migrate` stops the deployment.

    `collectstatic` runs no system check, so a Docker build without the key still works.
    """
    if settings.NEMI_HASH_KEY:
        return []
    if settings.DEBUG:
        return [
            Warning(
                "NEMI_HASH_KEY is not set: emails are hashed with SECRET_KEY.",
                hint="Fine for local development only. Set NEMI_HASH_KEY before closing "
                "real requests.",
                id="proofs.W001",
            )
        ]
    return [
        Error(
            "NEMI_HASH_KEY is not set.",
            hint="It keys the email hashes of the registry. Generate it once, set the same "
            "value wherever Django writes to this database, and never change it.",
            id="proofs.E001",
        )
    ]
