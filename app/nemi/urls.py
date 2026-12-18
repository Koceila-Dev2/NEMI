"""Root URL configuration."""

from django.contrib import admin
from django.urls import include, path

from nemi.views import healthz

urlpatterns = [
    path("", include("dsr.slack_review")),
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
    path("api/internal/", include("api.urls")),
    path("accounts/", include("dashboard.auth_urls")),
    path("", include("dashboard.urls")),
]
