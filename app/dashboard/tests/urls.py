"""URLs for the layout tests, independent of the project's root URLconf."""

from django.urls import include, path

urlpatterns = [
    path("", include("dashboard.urls")),
]
