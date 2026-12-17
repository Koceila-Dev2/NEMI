"""Routes of the DPO pages, mounted at the root of the site."""

from django.conf import settings
from django.urls import path
from django.views.generic import TemplateView

from dashboard.views import HomeView

app_name = "dashboard"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
]

if settings.DEBUG:
    urlpatterns += [
        path(
            "styleguide/",
            TemplateView.as_view(template_name="dashboard/styleguide.html"),
            name="styleguide",
        ),
    ]
