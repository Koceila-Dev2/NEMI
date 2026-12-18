"""Routes of the DPO pages, mounted at the root of the site."""

from django.conf import settings
from django.urls import path
from django.views.generic import TemplateView

from dashboard.views import (
    BoardView,
    CertificateView,
    DecisionView,
    HomeView,
    RegisterExportView,
    RegisterView,
    RequestDetailView,
    ToolSettingsView,
    ToolsView,
    certificate_json,
)

app_name = "dashboard"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("board/", BoardView.as_view(), name="board"),
    path("requests/<int:pk>/", RequestDetailView.as_view(), name="request-detail"),
    path("requests/<int:pk>/decide/", DecisionView.as_view(), name="request-decide"),
    path("tools/", ToolsView.as_view(), name="tools"),
    path("tools/<int:pk>/", ToolSettingsView.as_view(), name="tool-settings"),
    path("registry/", RegisterView.as_view(), name="registry"),
    path("registry/export.csv", RegisterExportView.as_view(), name="registry-export"),
    # Public, opened from the confirmation email. proofs.services.CERTIFICATE_PATH builds
    # this same URL: keep them equal (a test checks it).
    path("certificates/<str:token>/", CertificateView.as_view(), name="certificate"),
    path("certificates/<str:token>/certificate.json", certificate_json, name="certificate-json"),
]

if settings.DEBUG:
    urlpatterns += [
        path(
            "styleguide/",
            TemplateView.as_view(template_name="dashboard/styleguide.html"),
            name="styleguide",
        ),
    ]
