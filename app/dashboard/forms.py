"""Forms of the DPO pages."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UsernameField

from connectors.models import Connector


class SignInForm(AuthenticationForm):
    """Sign-in with the work email, which is the account's username, and a password."""

    username = UsernameField(
        label="Work email",
        widget=forms.EmailInput(
            attrs={
                "autofocus": True,
                "autocomplete": "email",
                "class": "field",
                "placeholder": "you@company.com",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "class": "field"}),
    )

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "That email and password do not match. Check them and try again.",
    }

    def clean_username(self) -> str:
        """Accept the email in any case. NEMI stores it lowercase, but an account made by
        `createsuperuser` or in the admin keeps the case it was typed with: use that one."""
        email = self.cleaned_data["username"].strip()
        users = get_user_model().objects
        if users.filter(username=email.lower()).exists():
            return email.lower()
        stored = list(users.filter(username__iexact=email).values_list("username", flat=True)[:2])
        return stored[0] if len(stored) == 1 else email.lower()


class ConnectorSettingsForm(forms.ModelForm):
    """What a DPO can change on a connected tool: on or paused, real or simulated.

    Secrets are not editable here: they stay in the automation's vault, the connector only
    keeps their name.
    """

    class Meta:
        model = Connector
        fields = ["enabled", "mode"]
        labels = {"enabled": "Active", "mode": "Mode"}
        widgets = {
            "enabled": forms.CheckboxInput(attrs={"class": "h-4 w-4 accent-brand"}),
            "mode": forms.Select(attrs={"class": "field py-1.5"}),
        }
