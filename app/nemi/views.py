"""Project-level views."""

from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def healthz(request: HttpRequest) -> JsonResponse:
    """Liveness probe used by the hosting platform."""
    return JsonResponse({"status": "ok"})
