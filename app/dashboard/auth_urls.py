"""Sign-in and sign-out, mounted at /accounts/ under Django's usual names (`login`, `logout`)."""

from django.urls import path

from dashboard.views import SignInView, SignOutView

urlpatterns = [
    path("login/", SignInView.as_view(), name="login"),
    path("logout/", SignOutView.as_view(), name="logout"),
]
