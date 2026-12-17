"""Views of the DPO pages."""

from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import TemplateView

from dashboard.forms import SignInForm


class SignInView(auth_views.LoginView):
    """Sign-in page. A signed-in user goes straight to the dashboard."""

    template_name = "dashboard/sign_in.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True
    next_page = reverse_lazy("dashboard:home")


class SignOutView(auth_views.LogoutView):
    """Sign-out (POST only), back to the sign-in page."""

    next_page = reverse_lazy("login")


class HomeView(LoginRequiredMixin, TemplateView):
    """Dashboard of the DPO. J10 fills it with the organization's requests."""

    template_name = "dashboard/home.html"
