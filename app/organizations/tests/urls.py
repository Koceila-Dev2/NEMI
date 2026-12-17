"""Test-only routes: a minimal detail page built on OrganizationScopedMixin."""

from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from django.views import View

from dsr.models import DeletionRequest
from organizations.scoping import OrganizationScopedMixin


class RequestDetail(OrganizationScopedMixin, View):
    model = DeletionRequest

    def get(self, request: HttpRequest, pk: int) -> JsonResponse:
        deletion_request = get_object_or_404(self.get_queryset(), pk=pk)
        return JsonResponse({"id": deletion_request.pk, "status": deletion_request.status})


urlpatterns = [path("requests/<int:pk>/", RequestDetail.as_view())]
