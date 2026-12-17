"""Public erasure certificate (J13)."""

import hashlib

import pytest
from django.urls import reverse

from dashboard import demo
from dsr.models import DeletionRequest, Status
from organizations.models import Membership
from proofs.models import DeletionProof
from proofs.services import certificate_path

pytestmark = pytest.mark.django_db


@pytest.fixture
def certified(monkeypatch) -> DeletionRequest:
    """A closed showcase request with its certificate."""
    monkeypatch.setattr("dsr.webhooks.post_webhook", lambda name, payload: None)
    organization = demo.ensure_organization()
    demo.seed_showcase(organization)
    return DeletionRequest.objects.get(external_id=f"{demo.SHOWCASE_PREFIX}07")


def test_route_is_the_one_the_confirmation_email_links_to(certified) -> None:
    url = reverse("dashboard:certificate", args=[certified.certificate_token])

    assert url == certificate_path(certified)


def test_certificate_opens_without_login_and_holds_no_personal_data(client, certified) -> None:
    response = client.get(certificate_path(certified))

    html = response.content.decode()
    assert response.status_code == 200
    assert "Fingerprint verified" in html
    assert certified.certificate_sha256 in html
    assert "Customer profile" in html and "Airtable" in html
    assert "@" not in html.split("<main", 1)[1].split("</main>", 1)[0]
    assert "fabre" not in html.lower()
    assert response["X-Robots-Tag"] == "noindex, nofollow"
    assert response["Referrer-Policy"] == "no-referrer"


def test_json_hashes_to_the_printed_fingerprint(client, certified) -> None:
    response = client.get(reverse("dashboard:certificate-json", args=[certified.certificate_token]))

    assert response.status_code == 200
    assert hashlib.sha256(response.content).hexdigest() == certified.certificate_sha256


def test_changed_proof_shows_a_mismatch(client, certified) -> None:
    DeletionProof.objects.filter(request=certified).update(remaining=1)

    html = client.get(certificate_path(certified)).content.decode()

    assert "Fingerprint mismatch" in html


@pytest.mark.parametrize("token", ["unknown-token", ""])
def test_unknown_token_is_a_404(client, certified, token) -> None:
    assert client.get(f"/certificates/{token}/").status_code == 404


def test_request_without_certificate_has_no_page(client, certified) -> None:
    pending = DeletionRequest.objects.filter(status=Status.PENDING_VALIDATION).first()
    pending.certificate_token = "not-yet-certified"
    pending.save(update_fields=["certificate_token"])

    assert client.get("/certificates/not-yet-certified/").status_code == 404


def test_detail_links_to_the_certificate(dpo_client, dpo, certified) -> None:
    Membership.objects.create(user=dpo, organization=certified.organization)

    html = dpo_client.get(reverse("dashboard:request-detail", args=[certified.pk])).content.decode()

    assert certificate_path(certified) in html
