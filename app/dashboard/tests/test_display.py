"""Status words, countdown and masked email shown to the DPO."""

from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from django.template import Context, Template

from dashboard import display
from dsr.models import Status

PARIS = ZoneInfo("Europe/Paris")
NOW = datetime(2026, 12, 17, 15, 0, tzinfo=PARIS)


def _deadline(age_days: float, status: str = Status.PENDING_VALIDATION):
    received_at = NOW - timedelta(days=age_days)
    return display.deadline(received_at, received_at + timedelta(days=30), status, now=NOW)


@pytest.mark.parametrize("status", list(Status))
def test_every_status_has_words_and_a_color(status) -> None:
    badge = display.status_badge(status)

    assert badge.label
    assert "_" not in badge.label
    assert badge.css.startswith("bg-")


def test_closed_request_shows_how_it_ended() -> None:
    assert display.status_badge(Status.CLOSED, "deleted").label == "Deleted"
    assert display.status_badge(Status.CLOSED, "rejected").label == "Rejected"
    assert display.status_badge(Status.CLOSED).label == "Closed"


@pytest.mark.parametrize(
    ("age_days", "level", "label"),
    [
        (0, "green", "30 days left"),
        (19.9, "green", "10 days left"),
        (20, "orange", "10 days left"),
        (26.9, "orange", "3 days left"),
        (27, "red", "3 days left"),
        (29, "red", "1 day left"),
        (30, "red", "Due today"),
        (31, "red", "1 day overdue"),
        (33, "red", "3 days overdue"),
    ],
)
def test_countdown_follows_the_alert_days(age_days, level, label) -> None:
    deadline = _deadline(age_days)

    assert (deadline.level, deadline.label) == (level, label)


def test_final_request_has_no_countdown() -> None:
    assert _deadline(5, Status.CLOSED) is None
    assert _deadline(5, Status.NOT_APPLICABLE) is None


@pytest.mark.parametrize(
    ("email", "masked"),
    [
        ("julien.moreau@example.com", "j***@example.com"),
        ("  Emma@Example.com ", "E***@Example.com"),
        ("a" * 64, "aaaaaaaa…"),
        ("", ""),
    ],
)
def test_mask_email(email, masked) -> None:
    assert display.mask_email(email) == masked


def test_template_tags_render_the_components() -> None:
    request = SimpleNamespace(
        status=Status.NEEDS_REVIEW,
        received_at=NOW - timedelta(days=21),
        due_at=NOW + timedelta(days=9),
        sender_email="lea.garcia@example.com",
    )
    html = Template(
        "{% load nemi_ui %}{% status_badge request.status %}|{% deadline request %}|"
        "{{ request.sender_email|mask_email }}"
    ).render(Context({"request": request}))

    assert '<span class="badge bg-warning-soft text-warning">Needs review</span>' in html
    assert 'data-level="orange"' in html
    assert "l***@example.com" in html
