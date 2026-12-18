"""Dashboard (J10), request detail (J11), DPO decisions (J12) and connected tools (J9)."""

import pytest
from django.urls import reverse

from connectors.models import Connector
from dashboard import demo
from dsr.models import DeletionRequest, Status
from organizations.models import Membership, Organization

pytestmark = pytest.mark.django_db


@pytest.fixture
def webhooks(monkeypatch):
    """Webhooks the pages send to n8n, recorded instead of sent."""
    sent = []
    monkeypatch.setattr(
        "dsr.webhooks.post_webhook", lambda name, payload: sent.append((name, payload))
    )
    return sent


@pytest.fixture
def demo_shop(webhooks, dpo) -> Organization:
    """The showcase organization, with the test DPO as its DPO."""
    organization = demo.ensure_organization()
    Membership.objects.create(user=dpo, organization=organization, role=Membership.Role.DPO)
    demo.seed_showcase(organization)
    return organization


@pytest.fixture
def other_shop(django_user_model) -> DeletionRequest:
    """A request of another organization, that the test DPO must never see."""
    organization = Organization.objects.create(name="Other", slug="other", dpo_email="o@ex.com")
    return DeletionRequest.objects.create(
        organization=organization,
        channel="email",
        external_id="other-1",
        sender_email="secret.person@example.org",
        received_at=organization.created_at,
        status=Status.PENDING_VALIDATION,
    )


def _showcase(key: str) -> DeletionRequest:
    return DeletionRequest.objects.get(external_id=f"{demo.SHOWCASE_PREFIX}{key}")


@pytest.fixture
def decide(django_capture_on_commit_callbacks):
    """POST a decision and run what waits for the commit (the webhooks), as in production."""

    def post(client, request: DeletionRequest, action: str, **data):
        url = reverse("dashboard:request-decide", args=[request.pk])
        with django_capture_on_commit_callbacks(execute=True):
            return client.post(url, {"action": action, **data})

    return post


# Dashboard


def test_dashboard_lists_what_waits_for_the_dpo(dpo_client, demo_shop, other_shop) -> None:
    html = dpo_client.get("/").content.decode()

    assert "6 requests waiting for you" not in html  # needs_info does not wait for the DPO
    assert "5 requests waiting for you" in html
    assert "Most urgent:" in html and 'data-level="red"' in html
    assert "3 tools connected" in html and "Airtable, Gmail, Supabase" in html
    assert "m***@example.net" in html
    assert "margaux.delorme@example.net" not in html  # lists never show a full address
    assert "Third party" in html and "Injection suspected" in html
    assert "Anonymized" in html
    assert "secret.person" not in html and "s***@example.org" not in html


def test_board_fragment_has_no_layout(dpo_client, demo_shop) -> None:
    response = dpo_client.get(reverse("dashboard:board"), HTTP_HX_REQUEST="true")

    html = response.content.decode()
    assert response.status_code == 200
    assert "Waiting for you" in html
    assert "<html" not in html and 'aria-label="Main"' not in html


def test_board_after_the_session_ended_sends_the_page_to_sign_in(client) -> None:
    response = client.get(reverse("dashboard:board"), HTTP_HX_REQUEST="true")

    assert response.status_code == 200
    assert response["HX-Redirect"] == "/accounts/login/?next=/"


def test_dashboard_polls_every_3_seconds(dpo_client) -> None:
    html = dpo_client.get("/").content.decode()

    assert 'hx-get="/board/"' in html
    assert "every 3s" in html


def test_dashboard_refresh_is_quiet(dpo_client) -> None:
    """The 3-second refresh runs without the page transition or the progress bar."""
    html = dpo_client.get("/").content.decode()

    assert 'hx-swap="innerHTML transition:false"' in html
    assert 'hx-indicator="this"' in html
    # The links inside the board must not inherit the refresh settings.
    assert 'hx-disinherit="hx-select hx-swap hx-indicator"' in html


def test_empty_dashboard(dpo_client) -> None:
    html = dpo_client.get("/").content.decode()

    assert "Nothing waiting for you" in html
    assert "No request yet" in html


# Detail


def test_detail_shows_summary_findings_and_timeline(dpo_client, demo_shop) -> None:
    request = _showcase("01")

    html = dpo_client.get(reverse("dashboard:request-detail", args=[request.pk])).content.decode()

    assert "Request from m***@example.net" in html
    assert request.ai_summary in html
    assert "Customer profile" in html and "Newsletter subscriptions" in html
    assert "Airtable" in html
    assert "Person found: waiting for your approval" in html
    assert "Approve deletion" in html and "Reject with reason" in html
    assert "margaux.delorme@example.net" in html  # the original message, for the DPO only
    assert "hx-select" not in html  # nothing moves on its own: no refresh


def test_detail_of_another_organization_is_a_404(dpo_client, demo_shop, other_shop) -> None:
    response = dpo_client.get(reverse("dashboard:request-detail", args=[other_shop.pk]))

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("key", "alert"),
    [
        ("04", "Sent on behalf of someone else"),
        ("05", "The message tries to give orders to the assistant"),
        ("06", "More than one profile matches this address"),
    ],
)
def test_detail_explains_why_a_request_waits(dpo_client, demo_shop, key, alert) -> None:
    request = _showcase(key)

    html = dpo_client.get(reverse("dashboard:request-detail", args=[request.pk])).content.decode()

    assert alert in html


def test_closed_request_shows_its_proof_without_personal_data(dpo_client, demo_shop) -> None:
    request = _showcase("07")

    html = dpo_client.get(reverse("dashboard:request-detail", args=[request.pk])).content.decode()

    assert "an anonymized person" in html
    assert "after 1 day" in html
    assert "Deleted · 0 left" in html
    assert request.certificate_sha256 in html
    assert "thomas.fabre" not in html


# Decisions


def test_approve_sends_one_execution_webhook(dpo_client, demo_shop, webhooks, decide) -> None:
    request = _showcase("01")

    first = decide(dpo_client, request, "approve")
    second = decide(dpo_client, request, "approve")  # double click

    assert first.status_code == second.status_code == 302
    request.refresh_from_db()
    assert request.status == Status.APPROVED
    assert [name for name, _ in webhooks] == ["execute-deletion"]
    html = dpo_client.get(first["Location"]).content.decode()
    assert "Deleting in the connected tools" in html
    assert 'hx-select="#detail"' in html  # the page follows the deletion on its own
    assert 'hx-swap="outerHTML transition:false"' in html  # quietly: no page transition
    # The "Dashboard" breadcrumb must not inherit hx-select="#detail", or it lands on a blank page.
    assert 'hx-disinherit="hx-select hx-swap hx-indicator"' in html


def test_reject_needs_a_reason(dpo_client, demo_shop, webhooks, decide) -> None:
    request = _showcase("04")

    decide(dpo_client, request, "reject", reason="   ")
    request.refresh_from_db()
    assert request.status == Status.NEEDS_REVIEW
    assert webhooks == []

    decide(dpo_client, request, "reject", reason="Only Clara can ask for her own data.")
    request.refresh_from_db()
    assert request.status == Status.REJECTED
    assert [name for name, _ in webhooks] == ["send-refusal"]


@pytest.mark.parametrize(
    ("action", "status"),
    [("confirm", Status.PENDING_VALIDATION), ("dismiss", Status.NOT_APPLICABLE)],
)
def test_review_confirmed_or_dismissed(dpo_client, demo_shop, action, status, decide) -> None:
    request = _showcase("05")

    decide(dpo_client, request, action)

    request.refresh_from_db()
    assert request.status == status


def test_wrong_state_changes_nothing(dpo_client, demo_shop, webhooks, decide) -> None:
    request = _showcase("07")  # closed

    response = decide(dpo_client, request, "approve")

    assert response.status_code == 302
    request.refresh_from_db()
    assert request.status == Status.CLOSED
    assert webhooks == []


def test_viewer_cannot_decide(client, demo_shop, django_user_model, webhooks, decide) -> None:
    viewer = django_user_model.objects.create_user(username="viewer@example.com")
    Membership.objects.create(user=viewer, organization=demo_shop, role=Membership.Role.VIEWER)
    client.force_login(viewer)
    request = _showcase("01")

    response = decide(client, request, "approve")

    assert response.status_code == 403
    request.refresh_from_db()
    assert request.status == Status.PENDING_VALIDATION
    html = client.get(reverse("dashboard:request-detail", args=[request.pk])).content.decode()
    assert "Only a DPO or an admin of this organization can decide." in html


def test_decision_elsewhere_is_a_404(dpo_client, other_shop, webhooks, decide) -> None:
    response = decide(dpo_client, other_shop, "approve")

    assert response.status_code == 404
    assert webhooks == []


def test_decide_accepts_only_post(dpo_client, demo_shop) -> None:
    url = reverse("dashboard:request-decide", args=[_showcase("01").pk])

    assert dpo_client.get(url).status_code == 405


# Connected tools


def test_tools_page_shows_connected_and_coming_soon(dpo_client, demo_shop) -> None:
    html = dpo_client.get(reverse("dashboard:tools")).content.decode()

    for name in ("Gmail", "Supabase", "Airtable"):
        assert name in html
    assert html.count(">Active<") == 3
    assert html.count('type="submit" class="btn-secondary ml-auto">Save<') == 3
    assert "Coming soon" in html and "HubSpot" in html
    assert "CLIENT_DEMO_DATABASE_URL" in html  # the secret's name, never its value


def _airtable(organization: Organization) -> Connector:
    return Connector.objects.get(organization=organization, system="airtable")


def _settings(connector: Connector, enabled: bool, mode: str) -> dict[str, str]:
    data = {f"tool-{connector.pk}-mode": mode}
    if enabled:
        data[f"tool-{connector.pk}-enabled"] = "on"
    return data


def test_dpo_pauses_a_tool_and_switches_its_mode(dpo_client, demo_shop) -> None:
    airtable = _airtable(demo_shop)
    url = reverse("dashboard:tool-settings", args=[airtable.pk])

    response = dpo_client.post(url, _settings(airtable, False, "simulated"), follow=True)

    airtable.refresh_from_db()
    assert (airtable.enabled, airtable.mode) == (False, "simulated")
    html = response.content.decode()
    assert "Airtable saved: paused, simulated mode." in html
    assert ">Paused<" in html
    assert response.redirect_chain[-1][0].endswith("/tools/#tool-airtable")
    # The dashboard lists only the active tools.
    assert "2 tools connected" in dpo_client.get(reverse("dashboard:home")).content.decode()


def test_saving_the_same_settings_changes_nothing(dpo_client, demo_shop) -> None:
    airtable = _airtable(demo_shop)
    before = airtable.updated_at
    url = reverse("dashboard:tool-settings", args=[airtable.pk])

    response = dpo_client.post(url, _settings(airtable, True, "real"), follow=True)

    airtable.refresh_from_db()
    assert airtable.updated_at == before
    assert "Airtable: nothing changed." in response.content.decode()


def test_an_unknown_mode_is_refused(dpo_client, demo_shop) -> None:
    airtable = _airtable(demo_shop)
    url = reverse("dashboard:tool-settings", args=[airtable.pk])

    response = dpo_client.post(url, _settings(airtable, False, "dry-run"), follow=True)

    airtable.refresh_from_db()
    assert (airtable.enabled, airtable.mode) == (True, "real")
    assert "these settings could not be saved" in response.content.decode()


def test_viewer_sees_the_tools_but_cannot_change_them(client, demo_shop, django_user_model) -> None:
    viewer = django_user_model.objects.create_user(username="viewer@example.com")
    Membership.objects.create(user=viewer, organization=demo_shop, role=Membership.Role.VIEWER)
    client.force_login(viewer)
    airtable = _airtable(demo_shop)

    html = client.get(reverse("dashboard:tools")).content.decode()
    response = client.post(
        reverse("dashboard:tool-settings", args=[airtable.pk]), _settings(airtable, False, "real")
    )

    assert "Airtable" in html and ">Save<" not in html
    assert response.status_code == 403
    airtable.refresh_from_db()
    assert airtable.enabled


def test_tools_of_another_organization_are_out_of_reach(dpo_client, demo_shop) -> None:
    other = Organization.objects.create(name="Other", slug="other", dpo_email="o@ex.com")
    theirs = Connector.objects.create(organization=other, system="airtable", enabled=True)
    url = reverse("dashboard:tool-settings", args=[theirs.pk])

    assert dpo_client.post(url, _settings(theirs, False, "real")).status_code == 404
    theirs.refresh_from_db()
    assert theirs.enabled


def test_tool_settings_need_a_post(dpo_client, demo_shop) -> None:
    url = reverse("dashboard:tool-settings", args=[_airtable(demo_shop).pk])

    assert dpo_client.get(url).status_code == 405
