"""Root URL configuration."""

from django.contrib import admin
from django.urls import include, path

from nemi.views import healthz

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
    path("api/internal/", include("api.urls")),
    path("", include("dashboard.urls")),
]
