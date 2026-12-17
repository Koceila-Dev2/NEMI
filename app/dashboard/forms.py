"""Forms of the DPO pages."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField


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
