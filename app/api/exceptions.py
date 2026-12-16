"""Maps business errors of the internal API to HTTP responses."""

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from dsr.services import TransitionNotAllowed


def handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """DRF exception handler: a forbidden transition is a 409 with the current status."""
    if isinstance(exc, TransitionNotAllowed):
        return Response(
            {
                "detail": f"Transition from {exc.from_status} to {exc.to_status} is not allowed.",
                "status": exc.from_status,
            },
            status=status.HTTP_409_CONFLICT,
        )
    return exception_handler(exc, context)
