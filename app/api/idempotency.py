"""`Idempotency-Key` support: a replayed call gets the stored response, and runs nothing."""

from collections.abc import Callable
from functools import wraps
from typing import Any

from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response

from api.models import IdempotencyKey

HEADER = "Idempotency-Key"
REPLAY_HEADER = "Idempotent-Replayed"


def _replay(stored: IdempotencyKey) -> Response:
    response = Response(stored.response_body, status=stored.response_status)
    response[REPLAY_HEADER] = "true"
    return response


def idempotent(endpoint: str, *, required: bool = True) -> Callable:
    """Decorate an APIView method so that it runs at most once per `Idempotency-Key`.

    With `required=False`, a call without the header simply runs as usual.
    The key is scoped to the request in the URL, so a key reused by mistake for another request
    runs that call instead of returning the first request's answer.
    Only successful (2xx) responses are stored, so a caller can fix a bad request or retry
    after a server error with the same key. If two calls with the same key race, the loser's
    work is rolled back and it gets the winner's response.
    """

    def decorator(method: Callable[..., Response]) -> Callable[..., Response]:
        @wraps(method)
        def wrapper(view: Any, request: Request, *args: Any, **kwargs: Any) -> Response:
            key = request.headers.get(HEADER, "").strip()
            if not key and not required:
                return method(view, request, *args, **kwargs)
            if not key:
                return Response(
                    {"detail": f"The {HEADER} header is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if len(key) > 255:
                return Response(
                    {"detail": f"The {HEADER} header is too long (255 max)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            scope = endpoint
            if "request_id" in kwargs:
                scope = f"{endpoint}:{kwargs['request_id']}"
            stored = IdempotencyKey.objects.filter(key=key, endpoint=scope).first()
            if stored is not None:
                return _replay(stored)

            try:
                with transaction.atomic():
                    response = method(view, request, *args, **kwargs)
                    if status.is_success(response.status_code):
                        IdempotencyKey.objects.create(
                            key=key,
                            endpoint=scope,
                            response_status=response.status_code,
                            response_body=response.data,
                        )
            except IntegrityError:
                stored = IdempotencyKey.objects.filter(key=key, endpoint=scope).first()
                if stored is None:
                    raise
                return _replay(stored)
            return response

        return wrapper

    return decorator
