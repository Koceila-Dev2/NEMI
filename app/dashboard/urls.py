"""Routes of the DPO pages, mounted at the root of the site."""

from django.conf import settings
from django.urls import path
from django.views.generic import TemplateView

from dashboard.views import BoardView, DecisionView, HomeView, RequestDetailView, ToolsView

app_name = "dashboard"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("board/", BoardView.as_view(), name="board"),
    path("requests/<int:pk>/", RequestDetailView.as_view(), name="request-detail"),
    path("requests/<int:pk>/decide/", DecisionView.as_view(), name="request-decide"),
    path("tools/", ToolsView.as_view(), name="tools"),
]

if settings.DEBUG:
    urlpatterns += [
        path(
            "styleguide/",
            TemplateView.as_view(template_name="dashboard/styleguide.html"),
            name="styleguide",
        ),
    ]
