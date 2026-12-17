"""Service-token authentication for calls from n8n."""

import hmac
from typing import Any

from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from rest_framework.request import Request


class ServiceClient:
    """The authenticated caller of the internal API: n8n, not a human user."""

    is_authenticated = True
    is_anonymous = False

    def __str__(self) -> str:
        return "n8n service"


class ServiceTokenAuthentication(BaseAuthentication):
    """Checks `Authorization: Bearer <N8N_SERVICE_TOKEN>` in constant time."""

    keyword = "Bearer"

    def authenticate(self, request: Request) -> tuple[ServiceClient, None] | None:
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != self.keyword.lower().encode():
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("Invalid Authorization header.")

        expected = settings.N8N_SERVICE_TOKEN
        if not expected or not hmac.compare_digest(parts[1], expected.encode()):
            raise AuthenticationFailed("Invalid token.")
        return ServiceClient(), None

    def authenticate_header(self, request: Request) -> str:
        return self.keyword


class IsServiceClient(BasePermission):
    """Only the n8n service may call the internal API."""

    def has_permission(self, request: Request, view: Any) -> bool:
        return isinstance(request.user, ServiceClient)
