"""Maps business errors of the internal API to HTTP responses."""

import logging
from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from connectors.supabase import ConnectorUnavailable
from dsr.services import TransitionNotAllowed
from proofs.services import AttemptMismatch, MailNotLogged

logger = logging.getLogger(__name__)


def handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """DRF exception handler: a forbidden transition is a 409 with the current status."""
    if isinstance(exc, TransitionNotAllowed):
        return Response(
            {"detail": exc.detail, "status": exc.from_status},
            status=status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, AttemptMismatch):
        return Response(
            {"detail": str(exc), "attempt": exc.expected},
            status=status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, MailNotLogged):
        return Response(
            {"detail": str(exc), "status": exc.status, "missing_mail": exc.mail_type},
            status=status.HTTP_409_CONFLICT,
        )
    if isinstance(exc, ConnectorUnavailable):
        logger.warning("Client database connector unavailable: %s", exc)
        return Response(
            {"detail": "The client database cannot be reached. Try again later."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return exception_handler(exc, context)
