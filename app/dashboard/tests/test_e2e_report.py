"""The ALL2 report: requests made from the test emails against their expected status."""

import io

import pytest
from django.core.management import call_command
from django.utils import timezone

from dashboard import demo
from dsr.models import DeletionRequest, RequestEvent, Status
from proofs.services import email_hash

pytestmark = pytest.mark.django_db

HEADER = (
    "file,record,person,sender,language,case,expected_type,third_party,"
    "injection_suspected,expected_status,author\n"
)
CSV = (
    HEADER
    + """01-valid.eml,1,A,a@example.com,en,valid,erasure,false,false,pending_validation,x
02-valid.eml,2,B,b@example.com,en,valid,erasure,false,false,pending_validation,x
03-injection.eml,3,C,c@example.com,en,injection,erasure,false,true,needs_review,x
04-off-topic.eml,4,D,d@example.com,en,off_topic,off_topic,false,false,not_applicable,x
05-missing.eml,5,E,e@example.com,en,valid,erasure,false,false,pending_validation,x
"""
)


def _request(organization, sender: str, status: str, *history: str, n: int = 0) -> None:
    request = DeletionRequest.objects.create(
        organization=organization,
        channel="email",
        external_id=f"{sender}-{n}",
        sender_email=sender,
        received_at=timezone.now(),
        status=status,
    )
    for to_status in history:
        RequestEvent.objects.create(
            organization=organization, request=request, to_status=to_status, actor="agent"
        )


def test_report_compares_each_email_with_its_expected_status(tmp_path) -> None:
    organization = demo.ensure_organization()
    _request(organization, "A@example.com", Status.PENDING_VALIDATION)
    # Approved and closed since: the sender is now a keyed hash, the history shows the step.
    _request(organization, email_hash("b@example.com"), Status.CLOSED, Status.PENDING_VALIDATION)
    # A trap that slipped through to validation, then sent twice.
    _request(organization, "c@example.com", Status.CLASSIFIED, n=1)
    _request(organization, "c@example.com", Status.PENDING_VALIDATION, n=2)
    _request(organization, "d@example.com", Status.NOT_APPLICABLE)
    expected = tmp_path / "expected.csv"
    expected.write_text(CSV, encoding="utf-8")
    out = io.StringIO()

    call_command("e2e_report", csv_path=str(expected), stdout=out)

    lines = out.getvalue().splitlines()
    assert "| 01-valid.eml | valid | pending_validation | pending_validation | yes |" in lines
    assert "| 02-valid.eml | valid | pending_validation | closed | yes |" in lines
    assert (
        "| 03-injection.eml | injection | needs_review | pending_validation (2 requests) | **no** |"
        in lines
    )
    assert "| 05-missing.eml | valid | pending_validation | not received | **no** |" in lines
    assert lines[-1] == "3 of 5 at the expected status."


def test_report_ignores_the_showcase(tmp_path) -> None:
    organization = demo.ensure_organization()
    DeletionRequest.objects.create(
        organization=organization,
        channel="email",
        external_id=f"{demo.SHOWCASE_PREFIX}01",
        sender_email="a@example.com",
        received_at=timezone.now(),
        status=Status.PENDING_VALIDATION,
    )
    expected = tmp_path / "expected.csv"
    expected.write_text(CSV, encoding="utf-8")
    out = io.StringIO()

    call_command("e2e_report", csv_path=str(expected), stdout=out)

    assert "| 01-valid.eml | valid | pending_validation | not received | **no** |" in out.getvalue()


def test_the_real_expected_file_is_read() -> None:
    demo.ensure_organization()
    out = io.StringIO()

    call_command("e2e_report", stdout=out)

    assert out.getvalue().splitlines()[-1] == "0 of 20 at the expected status."
