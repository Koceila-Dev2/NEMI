"""The transition service follows the contract's table, and nothing else."""

import itertools
import threading
import time

import pytest
from django.db import connection, transaction

from dsr.models import Actor, DeletionRequest, RequestEvent, Status
from dsr.services import TransitionNotAllowed, transition
from dsr.transitions import ALLOWED_TRANSITIONS, DPO_TRANSITIONS, is_allowed

pytestmark = pytest.mark.django_db

CONTRACT = {
    ("received", "classified"),
    ("classified", "not_applicable"),
    ("classified", "needs_review"),
    ("classified", "needs_info"),
    ("classified", "pending_validation"),
    ("needs_info", "classified"),
    ("needs_info", "needs_review"),
    ("needs_review", "pending_validation"),
    ("needs_review", "rejected"),
    ("needs_review", "not_applicable"),
    ("pending_validation", "approved"),
    ("pending_validation", "rejected"),
    ("approved", "deleted"),
    ("approved", "error"),
    ("deleted", "proof_stored"),
    ("error", "approved"),
    ("proof_stored", "closed"),
    ("rejected", "closed"),
}
ALL_PAIRS = [(a, b) for a, b in itertools.product(Status.values, Status.values) if a != b]


def _in(request: DeletionRequest, status: str) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(status=status)
    request.refresh_from_db()
    return request


def test_table_matches_the_contract() -> None:
    table = {(a, b) for a, targets in ALLOWED_TRANSITIONS.items() for b in targets}

    assert table == CONTRACT
    assert set(ALLOWED_TRANSITIONS) == set(Status.values)


def test_every_dpo_decision_is_an_allowed_transition() -> None:
    assert all(is_allowed(from_status, to_status) for from_status, to_status in DPO_TRANSITIONS)


@pytest.mark.parametrize(("from_status", "to_status"), sorted(CONTRACT))
def test_allowed_transition_updates_status_and_writes_one_event(
    deletion_request: DeletionRequest, from_status: str, to_status: str
) -> None:
    _in(deletion_request, from_status)

    result = transition(deletion_request, to_status, Actor.SYSTEM, note="test")

    assert result.status == to_status
    deletion_request.refresh_from_db()
    assert deletion_request.status == to_status
    event = RequestEvent.objects.get(request=deletion_request)
    assert (event.from_status, event.to_status, event.actor, event.note) == (
        from_status,
        to_status,
        "system",
        "test",
    )
    assert event.organization_id == deletion_request.organization_id


@pytest.mark.parametrize(
    ("from_status", "to_status"), [pair for pair in ALL_PAIRS if pair not in CONTRACT]
)
def test_forbidden_transition_raises_and_changes_nothing(
    deletion_request: DeletionRequest, from_status: str, to_status: str
) -> None:
    _in(deletion_request, from_status)

    with pytest.raises(TransitionNotAllowed) as error:
        transition(deletion_request, to_status, Actor.AGENT)

    assert (error.value.from_status, error.value.to_status) == (from_status, to_status)
    deletion_request.refresh_from_db()
    assert deletion_request.status == from_status
    assert not RequestEvent.objects.filter(request=deletion_request).exists()


@pytest.mark.parametrize("status", Status.values)
def test_replay_to_the_current_status_is_a_no_op(
    deletion_request: DeletionRequest, status: str
) -> None:
    _in(deletion_request, status)

    result = transition(deletion_request, status, Actor.AGENT)

    assert result.status == status
    assert not RequestEvent.objects.filter(request=deletion_request).exists()


@pytest.mark.parametrize("status", [Status.CLOSED, Status.NOT_APPLICABLE])
def test_final_statuses_have_no_exit(status: str) -> None:
    assert not any(is_allowed(status, target) for target in Status.values)


def test_accepts_a_request_id(deletion_request: DeletionRequest) -> None:
    result = transition(deletion_request.pk, Status.CLASSIFIED, Actor.AGENT)

    assert result.status == Status.CLASSIFIED


def test_uses_the_status_in_the_database_not_a_stale_copy(
    deletion_request: DeletionRequest,
) -> None:
    stale = DeletionRequest.objects.get(pk=deletion_request.pk)
    transition(deletion_request, Status.CLASSIFIED, Actor.AGENT)

    result = transition(stale, Status.PENDING_VALIDATION, Actor.AGENT)

    assert result.status == Status.PENDING_VALIDATION
    assert RequestEvent.objects.filter(request=deletion_request).count() == 2


@pytest.mark.django_db(transaction=True)
def test_concurrent_decisions_cannot_both_win(deletion_request: DeletionRequest) -> None:
    """Approve and Reject at the same moment: the row lock lets only one through."""
    if connection.vendor != "postgresql":
        pytest.skip("Row locks need Postgres: set TEST_DATABASE_URL.")
    _in(deletion_request, Status.PENDING_VALIDATION)
    first_holds_lock = threading.Event()
    errors: list[Exception] = []

    def approve() -> None:
        try:
            with transaction.atomic():
                transition(deletion_request.pk, Status.APPROVED, Actor.DPO)
                first_holds_lock.set()
                time.sleep(0.5)
        finally:
            connection.close()

    def reject() -> None:
        first_holds_lock.wait()
        try:
            transition(deletion_request.pk, Status.REJECTED, Actor.DPO)
        except TransitionNotAllowed as error:
            errors.append(error)
        finally:
            connection.close()

    threads = [threading.Thread(target=approve), threading.Thread(target=reject)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    deletion_request.refresh_from_db()
    assert deletion_request.status == Status.APPROVED
    assert len(errors) == 1
    assert RequestEvent.objects.filter(request=deletion_request).count() == 1
