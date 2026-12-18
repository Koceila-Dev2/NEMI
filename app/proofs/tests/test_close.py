"""close_request(): registry entry, anonymization, and nothing in clear after closed."""

import hashlib

import pytest

from dsr.models import DeletionRequest, MailLog, MailType, RequestEvent, Status
from dsr.services import TransitionNotAllowed, transition
from proofs import services
from proofs.models import RegistryEntry

pytestmark = pytest.mark.django_db

PERSONAL = ("jane@example.com", "Jane", "Doe", "Please delete my data, Jane Doe.")


def _result(system: str, obj: str) -> dict:
    return {
        "system": system,
        "object": obj,
        "found": 1,
        "deleted": 1,
        "remaining": 0,
        "response_sha256": "a" * 64,
        "error": None,
    }


def _with_personal_data(request: DeletionRequest) -> DeletionRequest:
    DeletionRequest.objects.filter(pk=request.pk).update(
        first_name="Jane",
        last_name="Doe",
        raw_text="Please delete my data, Jane Doe.",
        ai_type="erasure",
        ai_reason="Jane Doe asks for erasure.",
        ai_summary="Jane Doe wants her account deleted.",
    )
    request.refresh_from_db()
    return request


def _proof_stored(request: DeletionRequest) -> DeletionRequest:
    _with_personal_data(request)
    DeletionRequest.objects.filter(pk=request.pk).update(status=Status.APPROVED)
    services.record_proofs(
        request.pk, 1, [_result("supabase", "customers"), _result("airtable", "contacts")]
    )
    transition(request.pk, Status.PROOF_STORED, "system", "Note about jane@example.com.")
    request.refresh_from_db()
    return request


def _rejected(request: DeletionRequest) -> DeletionRequest:
    _with_personal_data(request)
    DeletionRequest.objects.filter(pk=request.pk).update(
        status=Status.REJECTED, decision_reason="Jane Doe owes an invoice."
    )
    request.refresh_from_db()
    return request


def _log(request: DeletionRequest, mail_type: str) -> None:
    MailLog.objects.create(request=request, mail_type=mail_type)


def _nothing_in_clear(request: DeletionRequest) -> None:
    request.refresh_from_db()
    values = [
        request.sender_email,
        request.first_name,
        request.last_name,
        request.raw_text,
        request.ai_reason,
        request.ai_summary,
        request.decision_reason,
        *RequestEvent.objects.filter(request=request).values_list("note", flat=True),
        *[str(v) for v in RegistryEntry.objects.filter(request=request).values().first().values()],
    ]
    for value in values:
        for personal in ("jane", "doe", "example.com"):
            assert personal not in str(value).lower()


def test_close_after_confirmation(deletion_request: DeletionRequest) -> None:
    request = _proof_stored(deletion_request)
    _log(request, MailType.CONFIRMATION)

    closed = services.close_request(request.pk)

    assert closed.status == Status.CLOSED
    assert closed.anonymized_at is not None
    entry = RegistryEntry.objects.get(request=request)
    assert entry.outcome == RegistryEntry.Outcome.DELETED
    assert entry.systems == ["airtable", "supabase"]
    assert entry.request_type == "erasure"
    assert entry.certificate_sha256 == request.certificate_sha256
    assert entry.email_sha256 == services.email_hash("jane@example.com")
    assert closed.ai_summary == "Erasure request closed: data deleted in airtable, supabase."
    _nothing_in_clear(request)


def test_close_after_refusal(deletion_request: DeletionRequest) -> None:
    request = _rejected(deletion_request)
    _log(request, MailType.REFUSAL)

    closed = services.close_request(request.pk)

    entry = RegistryEntry.objects.get(request=request)
    assert closed.status == Status.CLOSED
    assert entry.outcome == RegistryEntry.Outcome.REJECTED
    assert entry.systems == []
    _nothing_in_clear(request)


def test_ids_needed_for_replays_are_kept(deletion_request: DeletionRequest) -> None:
    request = _rejected(deletion_request)
    _log(request, MailType.REFUSAL)

    closed = services.close_request(request.pk)

    assert (closed.external_id, closed.thread_id) == ("msg-001", "thread-001")


@pytest.mark.parametrize(
    ("prepare", "missing"),
    [(_proof_stored, MailType.CONFIRMATION), (_rejected, MailType.REFUSAL)],
)
def test_close_needs_the_logged_mail(deletion_request, prepare, missing) -> None:
    request = prepare(deletion_request)

    with pytest.raises(services.MailNotLogged) as error:
        services.close_request(request.pk)

    assert error.value.mail_type == missing
    request.refresh_from_db()
    assert request.status != Status.CLOSED
    assert request.first_name == "Jane"
    assert not RegistryEntry.objects.filter(request=request).exists()


def test_the_wrong_mail_is_not_enough(deletion_request: DeletionRequest) -> None:
    request = _rejected(deletion_request)
    _log(request, MailType.CONFIRMATION)

    with pytest.raises(services.MailNotLogged):
        services.close_request(request.pk)


@pytest.mark.parametrize("status", [Status.RECEIVED, Status.APPROVED, Status.ERROR])
def test_only_proof_stored_or_rejected_can_close(deletion_request, status) -> None:
    DeletionRequest.objects.filter(pk=deletion_request.pk).update(status=status)

    with pytest.raises(TransitionNotAllowed):
        services.close_request(deletion_request.pk)


def test_replay_changes_nothing(deletion_request: DeletionRequest) -> None:
    request = _rejected(deletion_request)
    _log(request, MailType.REFUSAL)
    first = services.close_request(request.pk)
    events = RequestEvent.objects.filter(request=request).count()

    again = services.close_request(request.pk)

    assert again.status == Status.CLOSED
    assert again.sender_email == first.sender_email
    assert RegistryEntry.objects.filter(request=request).count() == 1
    assert RequestEvent.objects.filter(request=request).count() == events


def test_email_hash_is_keyed_and_normalized(settings) -> None:
    settings.NEMI_HASH_KEY = "key-1"
    first = services.email_hash(" Jane@Example.com ")

    assert first == services.email_hash("jane@example.com")
    assert first != hashlib.sha256(b"jane@example.com").hexdigest()
    settings.NEMI_HASH_KEY = "key-2"
    assert services.email_hash("jane@example.com") != first


def test_registry_entry_outlives_a_purge(deletion_request: DeletionRequest) -> None:
    request = _rejected(deletion_request)
    _log(request, MailType.REFUSAL)
    services.close_request(request.pk)

    DeletionRequest.objects.filter(pk=request.pk).delete()

    entry = RegistryEntry.objects.get()
    assert entry.request is None
    assert entry.outcome == RegistryEntry.Outcome.REJECTED


def test_hash_key_check(settings) -> None:
    from proofs.checks import check_hash_key

    settings.NEMI_HASH_KEY = "set"
    assert check_hash_key() == []
    settings.NEMI_HASH_KEY = ""
    settings.DEBUG = True
    assert [m.id for m in check_hash_key()] == ["proofs.W001"]
    settings.DEBUG = False
    assert [m.id for m in check_hash_key()] == ["proofs.E001"]


def test_no_fallback_on_secret_key_in_production(settings) -> None:
    from django.core.exceptions import ImproperlyConfigured

    settings.NEMI_HASH_KEY = ""
    settings.DEBUG = False
    with pytest.raises(ImproperlyConfigured):
        services.email_hash("jane@example.com")
    settings.DEBUG = True
    assert services.email_hash("jane@example.com") == services.email_hash("JANE@example.com")
