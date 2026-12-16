"""Root URL configuration."""

from django.contrib import admin
from django.urls import path

from nemi.views import healthz

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
]
