"""Sign-in and sign-out of the DPO pages (J9)."""

import pytest

from dashboard.tests.conftest import DPO_EMAIL, DPO_PASSWORD

pytestmark = pytest.mark.django_db


def test_dashboard_asks_anonymous_visitors_to_sign_in(client) -> None:
    response = client.get("/")

    assert response.status_code == 302
    assert response["Location"] == "/accounts/login/?next=/"


def test_sign_in_page_uses_the_public_layout(client) -> None:
    response = client.get("/accounts/login/")

    assert response.status_code == 200
    html = response.content.decode()
    assert "Sign in to your workspace" in html
    assert 'aria-label="Main"' not in html  # no sidebar before signing in
    assert 'hx-boost="false"' in html


@pytest.mark.parametrize("typed_email", [DPO_EMAIL, DPO_EMAIL.upper(), f"  {DPO_EMAIL} "])
def test_sign_in_leads_to_the_dashboard(client, dpo, typed_email) -> None:
    response = client.post("/accounts/login/", {"username": typed_email, "password": DPO_PASSWORD})

    assert response.status_code == 302
    assert response["Location"] == "/"
    assert client.get("/").status_code == 200


def test_sign_in_returns_to_the_page_asked_for(client, dpo) -> None:
    response = client.post(
        "/accounts/login/?next=/",
        {"username": DPO_EMAIL, "password": DPO_PASSWORD, "next": "/"},
    )

    assert response["Location"] == "/"


def test_wrong_password_shows_an_error(client, dpo) -> None:
    response = client.post("/accounts/login/", {"username": DPO_EMAIL, "password": "wrong"})

    assert response.status_code == 200
    assert "That email and password do not match" in response.content.decode()
    assert client.get("/").status_code == 302


def test_signed_in_user_skips_the_sign_in_page(dpo_client) -> None:
    response = dpo_client.get("/accounts/login/")

    assert response.status_code == 302
    assert response["Location"] == "/"


def test_sign_out_ends_the_session(dpo_client) -> None:
    response = dpo_client.post("/accounts/logout/")

    assert response.status_code == 302
    assert response["Location"] == "/accounts/login/"
    assert dpo_client.get("/").status_code == 302


def test_sidebar_shows_the_user_and_a_full_page_sign_out(dpo_client) -> None:
    html = dpo_client.get("/").content.decode()

    assert "Dana" in html
    assert 'action="/accounts/logout/" hx-boost="false"' in html


def test_an_account_created_with_capitals_can_sign_in(client, django_user_model) -> None:
    django_user_model.objects.create_user(username="Admin@Example.com", password=DPO_PASSWORD)

    response = client.post(
        "/accounts/login/", {"username": "admin@example.com", "password": DPO_PASSWORD}
    )

    assert response.status_code == 302
    assert client.get("/").status_code == 200
