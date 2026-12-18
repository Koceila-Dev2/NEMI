"""Run one Slack reconciliation worker per deployment."""

import logging
import time
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.db.models import F, Q

from dsr.models import SlackReview
from dsr.slack_review import config, sync

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    def handle(self, *args: Any, **options: Any) -> None:
        """Reconcile pending decisions and status changes until the worker stops."""
        c = config()
        if not c:
            raise CommandError("Missing or invalid Slack configuration")
        while True:
            close_old_connections()
            pending = (
                SlackReview.objects.filter(binding=c["binding"])
                .filter(Q(queued_at__isnull=False) | ~Q(shown=F("request__status")))
                .order_by("queued_at", "pk")
            )
            for pk in list(pending.values_list("pk", flat=True)):
                try:
                    sync(pk, c)
                except Exception:
                    logger.error("Slack reconciliation failed for request %s", pk)
            time.sleep(3)
