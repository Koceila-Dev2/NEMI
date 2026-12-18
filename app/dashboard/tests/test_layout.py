"""Base layout of the DPO pages (J7)."""

import pytest
from django.template import Context, Template
from django.test import RequestFactory

pytestmark = pytest.mark.django_db


def test_dashboard_uses_the_app_layout(dpo_client) -> None:
    response = dpo_client.get("/")

    assert response.status_code == 200
    html = response.content.decode()
    assert 'aria-current="page"' in html
    for promise in ("Open-weight AI", "Data stored in the EU", "No training on your data"):
        assert promise in html
    # Where the model provider runs is not guaranteed: the site never claims EU hosting for it.
    assert "EU-hosted" not in html and "zero training" not in html
    assert 'hx-boost="true"' in html
    assert "css/nemi.css" in html


def test_trust_badge_explains_itself_without_the_tooltip(dpo_client) -> None:
    """Screen readers and keyboard users do not get `title`: the sentence is also in the page."""
    html = dpo_client.get("/").content.decode()

    assert '<span class="sr-only">' in html
    assert "Where Groq runs the model is not guaranteed to be in the EU." in html


def test_assets_are_self_hosted(dpo_client) -> None:
    """No font or script from a third party: visitors' IP addresses stay with us."""
    html = dpo_client.get("/").content.decode()

    assert "fonts.googleapis.com" not in html
    assert "unpkg.com" not in html
    assert "cdn." not in html


def _render_nav(path: str, url_name: str, also: str = "") -> str:
    from django.urls import resolve

    request = RequestFactory().get(path)
    request.resolver_match = resolve(path)
    template = Template('{% load nemi_ui %}{% nav_link url_name "Label" "dashboard" also=also %}')
    return template.render(Context({"request": request, "url_name": url_name, "also": also}))


def test_nav_link_marks_the_current_page() -> None:
    html = _render_nav("/", "dashboard:home")

    assert 'href="/"' in html
    assert 'aria-current="page"' in html
    assert "nav-pill" in html


def test_nav_link_for_a_page_that_does_not_exist_yet_is_disabled() -> None:
    html = _render_nav("/", "dashboard:not-built-yet")

    assert 'aria-disabled="true"' in html
    assert "href=" not in html
    assert 'aria-current="page"' not in html
