"""Settings that only apply in production: hashed static files and the HTTPS redirect.

The test settings turn them off (no `collectstatic`, plain HTTP client), so these tests switch
them back on, to catch a missing static file or a redirected healthcheck before Railway does.
"""

import pytest
from django.conf import settings
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from dashboard import demo
from dsr.models import DeletionRequest

pytestmark = pytest.mark.django_db

MANIFEST_STORAGES = {
    **settings.STORAGES,
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}


@pytest.fixture
def collected_static(tmp_path):
    """`collectstatic` as the Docker build runs it, into a temporary STATIC_ROOT."""
    with override_settings(STATIC_ROOT=tmp_path, STORAGES=MANIFEST_STORAGES):
        call_command("collectstatic", interactive=False, verbosity=0)
        yield tmp_path


def test_collectstatic_hashes_every_asset(collected_static) -> None:
    hashed = {path.name for path in collected_static.rglob("*")}

    for name in ("nemi", "htmx.min", "favicon"):
        assert any(f.startswith(f"{name}.") and f.count(".") >= 2 for f in hashed), name
    assert "staticfiles.json" in hashed


def test_every_page_finds_its_static_files(collected_static, client, monkeypatch) -> None:
    """A `{% static %}` path missing from the manifest is a 500 in production."""
    monkeypatch.setattr("dsr.webhooks.post_webhook", lambda name, payload: None)
    organization = demo.ensure_organization()
    dpo, _ = demo.ensure_dpo(organization, "dpo@example.com")
    demo.seed_showcase(organization)
    request = DeletionRequest.objects.filter(organization=organization).first()

    assert client.get(reverse("login")).status_code == 200
    client.force_login(dpo)
    for url in (
        reverse("dashboard:home"),
        reverse("dashboard:board"),
        reverse("dashboard:tools"),
        reverse("dashboard:request-detail", args=[request.pk]),
    ):
        response = client.get(url)
        assert response.status_code == 200, url
        assert "/static/css/nemi.css" not in response.content.decode(), url  # hashed name


@override_settings(SECURE_SSL_REDIRECT=True)
def test_https_redirect_spares_the_healthcheck(client) -> None:
    assert client.get("/healthz").status_code == 200
    assert client.get("/healthz", HTTP_HOST="healthcheck.railway.app").status_code in (200, 400)

    response = client.get("/accounts/login/")
    assert response.status_code == 301
    assert response["Location"] == "https://testserver/accounts/login/"
    assert client.get("/accounts/login/", secure=True).status_code == 200
