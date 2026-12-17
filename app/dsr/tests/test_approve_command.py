"""`manage.py approve` approves like the dashboard and calls n8n once."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command

from dsr import webhooks
from dsr.models import DeletionRequest, Status

pytestmark = pytest.mark.django_db


@pytest.fixture
def sent(monkeypatch) -> list[tuple]:
    calls: list[tuple] = []
    monkeypatch.setattr(webhooks, "execute_deletion", lambda *a, **k: calls.append(a))
    return calls


def _in(request: DeletionRequest, status: str) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=status)
    return request


def test_approves_and_sends_the_webhook(
    deletion_request, sent, capsys, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)
    dpo = get_user_model().objects.create_user("dpo", password="x")

    with django_capture_on_commit_callbacks(execute=True):
        call_command("approve", str(deletion_request.pk), "--user", "dpo")

    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.APPROVED
    assert deletion_request.decided_by == dpo
    assert sent == [(deletion_request.pk, 1)]
    assert "approved, attempt 1" in capsys.readouterr().out


def test_second_run_sends_nothing(
    deletion_request, sent, capsys, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)

    with django_capture_on_commit_callbacks(execute=True):
        call_command("approve", str(deletion_request.pk))
        call_command("approve", str(deletion_request.pk))

    assert sent == [(deletion_request.pk, 1)]
    assert "already approved" in capsys.readouterr().out


def test_wrong_status_is_an_error(deletion_request, sent) -> None:
    with pytest.raises(CommandError, match="is received"):
        call_command("approve", str(deletion_request.pk))
    assert sent == []


def test_unknown_request_is_an_error(sent) -> None:
    with pytest.raises(CommandError, match="No request #999"):
        call_command("approve", "999")


def test_unknown_user_is_an_error(deletion_request, sent) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)

    with pytest.raises(CommandError, match="No user named ghost"):
        call_command("approve", str(deletion_request.pk), "--user", "ghost")
