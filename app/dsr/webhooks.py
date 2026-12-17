"""Calls from Django to n8n (docs/contract.md, section 4.4)."""

import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10


class WebhookError(Exception):
    """n8n could not be reached or did not accept the call."""


def post_webhook(name: str, payload: dict) -> None:
    """POST `payload` to `{N8N_WEBHOOK_BASE_URL}/webhook/{name}` with the `X-NEMI-Token` header.

    Does nothing but log a warning when no base URL is configured (local development).
    Raises `WebhookError` on a network error or a non-2xx answer.
    """
    base_url = settings.N8N_WEBHOOK_BASE_URL.rstrip("/")
    request_id = payload.get("request_id")
    if not base_url:
        logger.warning(
            "N8N_WEBHOOK_BASE_URL is not set: %s not sent for request %s", name, request_id
        )
        return
    if not base_url.startswith(("https://", "http://")):
        raise WebhookError("N8N_WEBHOOK_BASE_URL must be an http(s) URL.")

    http_request = urllib.request.Request(
        f"{base_url}/webhook/{name}",
        data=json.dumps(payload).encode(),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-NEMI-Token": settings.DJANGO_TO_N8N_TOKEN,
        },
    )
    try:
        with urllib.request.urlopen(http_request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
            status = response.status
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        logger.error("Webhook %s failed for request %s: %s", name, request_id, type(error).__name__)
        raise WebhookError(f"{name} failed: {type(error).__name__}") from error
    if not 200 <= status < 300:
        logger.error("Webhook %s answered %s for request %s", name, status, request_id)
        raise WebhookError(f"{name} answered {status}")


def execute_deletion(request_id: int, attempt: int) -> None:
    post_webhook("execute-deletion", {"request_id": request_id, "attempt": attempt})


def send_refusal(request_id: int, reason: str) -> None:
    post_webhook("send-refusal", {"request_id": request_id, "reason": reason})
