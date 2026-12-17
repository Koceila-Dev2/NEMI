"""Forms of the DPO pages."""

from django import forms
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
        """Accounts are stored with a lowercase email: accept any case."""
        return self.cleaned_data["username"].strip().lower()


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
