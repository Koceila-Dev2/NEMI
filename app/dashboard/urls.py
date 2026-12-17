"""Routes of the DPO pages, mounted at the root of the site."""

from django.conf import settings
from django.urls import path
from django.views.generic import TemplateView

app_name = "dashboard"

urlpatterns = [
    # Empty dashboard of the base layout (J7). J10 replaces it with the list of requests.
    path("", TemplateView.as_view(template_name="dashboard/home.html"), name="home"),
]

if settings.DEBUG:
    urlpatterns += [
        path(
            "styleguide/",
            TemplateView.as_view(template_name="dashboard/styleguide.html"),
            name="styleguide",
        ),
    ]
