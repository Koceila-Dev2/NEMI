"""DPO decisions move the request once and call n8n at most once."""

import threading
import time

import pytest
from django.contrib.auth import get_user_model
from django.db import connection, transaction

from dsr import decisions, webhooks
from dsr.models import DeletionRequest, RequestEvent, Status
from dsr.services import TransitionNotAllowed

pytestmark = pytest.mark.django_db


@pytest.fixture
def dpo():
    return get_user_model().objects.create_user("dpo", password="x")


@pytest.fixture
def sent(monkeypatch) -> list[tuple]:
    calls: list[tuple] = []
    monkeypatch.setattr(webhooks, "execute_deletion", lambda *a, **k: calls.append(("execute", *a)))
    monkeypatch.setattr(webhooks, "send_refusal", lambda *a, **k: calls.append(("refusal", *a)))
    return calls


def _in(request: DeletionRequest, status: str) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=status)
    request.refresh_from_db()
    return request


def test_approve_moves_and_calls_execute_deletion(
    deletion_request, dpo, sent, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)

    with django_capture_on_commit_callbacks(execute=True):
        decision = decisions.approve(deletion_request, dpo)

    assert decision.changed
    assert decision.request.status == Status.APPROVED
    assert decision.request.decided_by == dpo
    assert decision.request.decided_at is not None
    assert sent == [("execute", deletion_request.pk, 1)]
    event = RequestEvent.objects.get(request=deletion_request)
    assert (event.from_status, event.to_status, event.actor) == (
        "pending_validation",
        "approved",
        "dpo",
    )


def test_double_click_on_approve_calls_n8n_once(
    deletion_request, dpo, sent, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)

    with django_capture_on_commit_callbacks(execute=True):
        first = decisions.approve(deletion_request, dpo)
    with django_capture_on_commit_callbacks(execute=True):
        second = decisions.approve(deletion_request, dpo)

    assert (first.changed, second.changed) == (True, False)
    assert len(sent) == 1
    assert RequestEvent.objects.filter(request=deletion_request).count() == 1


def test_no_webhook_when_the_decision_is_rolled_back(
    deletion_request, dpo, sent, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)

    with django_capture_on_commit_callbacks(execute=True):
        try:
            with transaction.atomic():
                decisions.approve(deletion_request, dpo)
                raise RuntimeError("page crashed after the click")
        except RuntimeError:
            pass

    assert sent == []
    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.PENDING_VALIDATION


def test_failed_execution_webhook_moves_to_error(
    deletion_request, dpo, monkeypatch, django_capture_on_commit_callbacks
) -> None:
    def unreachable(*args, **kwargs) -> None:
        raise webhooks.WebhookError("n8n down")

    monkeypatch.setattr(webhooks, "execute_deletion", unreachable)
    _in(deletion_request, Status.PENDING_VALIDATION)

    with django_capture_on_commit_callbacks(execute=True):
        decisions.approve(deletion_request, dpo)

    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.ERROR
    last = RequestEvent.objects.filter(request=deletion_request).last()
    assert (last.from_status, last.to_status, last.actor) == ("approved", "error", "system")


def test_retry_starts_a_new_attempt(
    deletion_request, dpo, sent, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.ERROR)

    with django_capture_on_commit_callbacks(execute=True):
        decision = decisions.retry(deletion_request, dpo)
    with django_capture_on_commit_callbacks(execute=True):
        again = decisions.retry(deletion_request, dpo)

    assert decision.request.status == Status.APPROVED
    assert decision.request.attempt == 2
    assert not again.changed
    assert sent == [("execute", deletion_request.pk, 2)]


@pytest.mark.parametrize("status", [Status.PENDING_VALIDATION, Status.NEEDS_REVIEW])
def test_reject_with_reason_calls_send_refusal(
    deletion_request, dpo, sent, django_capture_on_commit_callbacks, status: str
) -> None:
    _in(deletion_request, status)

    with django_capture_on_commit_callbacks(execute=True):
        decision = decisions.reject(deletion_request, dpo, "  Invoices must be kept 10 years.  ")

    assert decision.request.status == Status.REJECTED
    assert decision.request.decision_reason == "Invoices must be kept 10 years."
    assert sent == [("refusal", deletion_request.pk, "Invoices must be kept 10 years.")]


@pytest.mark.parametrize("reason", ["", "   ", None])
def test_reject_requires_a_reason(deletion_request, dpo, sent, reason) -> None:
    _in(deletion_request, Status.PENDING_VALIDATION)

    with pytest.raises(decisions.ReasonRequired):
        decisions.reject(deletion_request, dpo, reason)

    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.PENDING_VALIDATION


def test_failed_refusal_webhook_keeps_the_rejection(
    deletion_request, dpo, monkeypatch, django_capture_on_commit_callbacks
) -> None:
    def unreachable(*args, **kwargs) -> None:
        raise webhooks.WebhookError("n8n down")

    monkeypatch.setattr(webhooks, "send_refusal", unreachable)
    _in(deletion_request, Status.PENDING_VALIDATION)

    with django_capture_on_commit_callbacks(execute=True):
        decisions.reject(deletion_request, dpo, "Out of scope.")

    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.REJECTED


def test_confirm_and_dismiss_call_nothing(
    deletion_request, dpo, sent, django_capture_on_commit_callbacks
) -> None:
    _in(deletion_request, Status.NEEDS_REVIEW)
    with django_capture_on_commit_callbacks(execute=True):
        confirmed = decisions.confirm(deletion_request, dpo)

    _in(deletion_request, Status.NEEDS_REVIEW)
    with django_capture_on_commit_callbacks(execute=True):
        dismissed = decisions.dismiss(deletion_request, dpo)

    assert confirmed.request.status == Status.PENDING_VALIDATION
    assert dismissed.request.status == Status.NOT_APPLICABLE
    assert sent == []


ACTIONS = {
    "approve": (decisions.approve, {Status.PENDING_VALIDATION}, Status.APPROVED),
    "retry": (decisions.retry, {Status.ERROR}, Status.APPROVED),
    "reject": (
        lambda r, u: decisions.reject(r, u, "reason"),
        {Status.PENDING_VALIDATION, Status.NEEDS_REVIEW},
        Status.REJECTED,
    ),
    "confirm": (decisions.confirm, {Status.NEEDS_REVIEW}, Status.PENDING_VALIDATION),
    "dismiss": (decisions.dismiss, {Status.NEEDS_REVIEW}, Status.NOT_APPLICABLE),
}
WRONG_STATUS = [
    (name, status)
    for name, (_, allowed, target) in ACTIONS.items()
    for status in Status.values
    if status not in allowed and status != target
]


@pytest.mark.parametrize(("action", "status"), WRONG_STATUS)
def test_action_in_the_wrong_status_is_refused(
    deletion_request, dpo, sent, action: str, status: str
) -> None:
    _in(deletion_request, status)
    decide = ACTIONS[action][0]

    with pytest.raises(TransitionNotAllowed):
        decide(deletion_request, dpo)

    deletion_request.refresh_from_db()
    assert deletion_request.status == status
    assert deletion_request.decided_by is None
    assert sent == []


@pytest.mark.django_db(transaction=True)
def test_two_simultaneous_approvals_call_n8n_once(deletion_request, dpo, monkeypatch) -> None:
    if connection.vendor != "postgresql":
        pytest.skip("Row locks need Postgres: set TEST_DATABASE_URL.")
    calls: list[int] = []

    def slow_record(request_id: int, attempt: int, **kwargs) -> None:
        calls.append(request_id)

    monkeypatch.setattr(webhooks, "execute_deletion", slow_record)
    _in(deletion_request, Status.PENDING_VALIDATION)
    start = threading.Barrier(2)

    def click() -> None:
        try:
            start.wait()
            with transaction.atomic():
                decisions.approve(deletion_request.pk, dpo)
                time.sleep(0.3)
        finally:
            connection.close()

    threads = [threading.Thread(target=click) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert calls == [deletion_request.pk]
    assert RequestEvent.objects.filter(request=deletion_request).count() == 1


@pytest.mark.django_db(transaction=True)
def test_webhooks_get_the_person_of_the_request(deletion_request, dpo, monkeypatch) -> None:
    received: list[dict] = []
    monkeypatch.setattr(webhooks, "execute_deletion", lambda *a, who=None: received.append(who))
    monkeypatch.setattr(webhooks, "send_refusal", lambda *a, who=None: received.append(who))
    DeletionRequest.objects.filter(pk=deletion_request.pk).update(
        first_name="Jane", last_name="Doe"
    )
    _in(deletion_request, Status.PENDING_VALIDATION)
    decisions.approve(deletion_request.pk, dpo)
    _in(deletion_request, Status.PENDING_VALIDATION)
    decisions.reject(deletion_request.pk, dpo, "Invoices must be kept.")

    expected = {
        "sender_email": "jane@example.com",
        "first_name": "Jane",
        "last_name": "Doe",
        "thread_id": "thread-001",
    }
    assert received == [expected, expected]
