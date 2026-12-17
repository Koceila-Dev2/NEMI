"""Deletion proofs and the erasure certificate. No personal data is stored or certified."""

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone

from dsr.models import Actor, DeletionRequest, MailLog, MailType, RequestEvent, RequestType, Status
from dsr.services import TransitionNotAllowed, transition
from proofs.models import DeletionProof, RegistryEntry

CERTIFICATE_VERSION = 1
CERTIFICATE_PATH = "/certificates/{token}/"


class AttemptMismatch(Exception):
    """The proofs are for another attempt than the request's current one. The API answers 409."""

    def __init__(self, request_id: int, expected: int, received: int) -> None:
        self.request_id = request_id
        self.expected = expected
        self.received = received
        super().__init__(f"Request #{request_id} is at attempt {expected}, not {received}.")


@dataclass(frozen=True)
class ProofOutcome:
    request: DeletionRequest

    @property
    def stored(self) -> bool:
        return bool(self.request.certificate_sha256)


def _failed(result: dict[str, Any]) -> bool:
    return bool(result["remaining"]) or bool(result.get("error"))


def build_certificate(request: DeletionRequest) -> dict[str, Any]:
    """Canonical content of the erasure certificate: ids, counts and hashes, no personal data.

    Rebuilt from the database at any time, so its SHA-256 can be checked again later.
    """
    proofs = DeletionProof.objects.filter(request=request, attempt=request.attempt).order_by(
        "system", "object"
    )
    deleted_event = (
        RequestEvent.objects.filter(request=request, to_status=Status.DELETED)
        .order_by("-created_at", "-pk")
        .first()
    )
    return {
        "certificate_version": CERTIFICATE_VERSION,
        "request_id": request.pk,
        "organization": request.organization.slug,
        "attempt": request.attempt,
        "deleted_at": deleted_event.created_at.isoformat() if deleted_event else None,
        "proofs": [
            {
                "system": proof.system,
                "object": proof.object,
                "found": proof.found,
                "deleted": proof.deleted,
                "remaining": proof.remaining,
                "response_sha256": proof.response_sha256,
            }
            for proof in proofs
        ],
    }


def certificate_sha256(certificate: dict[str, Any]) -> str:
    """SHA-256 of the certificate serialized as canonical JSON (sorted keys, no spaces)."""
    canonical = json.dumps(certificate, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


@transaction.atomic
def record_proofs(
    request: DeletionRequest | int, attempt: int, results: list[dict[str, Any]]
) -> ProofOutcome:
    """Store one proof per system and object, then move the request on.

    All results at `remaining = 0` without error: approved -> deleted -> proof_stored, with a
    certificate. Otherwise: approved -> error. The raw connector response and the error text
    are never stored. Replaying the same attempt returns the stored outcome.
    """
    request_id = request if isinstance(request, int) else request.pk
    locked = DeletionRequest.objects.select_for_update().get(pk=request_id)

    if attempt == locked.attempt:
        already_proven = locked.status in {Status.PROOF_STORED, Status.CLOSED}
        already_failed = (
            locked.status == Status.ERROR
            and DeletionProof.objects.filter(request=locked, attempt=attempt).exists()
        )
        if (already_proven and locked.certificate_sha256) or already_failed:
            return ProofOutcome(locked)
    if locked.status != Status.APPROVED:
        raise TransitionNotAllowed(request_id, locked.status, Status.DELETED)
    if attempt != locked.attempt:
        raise AttemptMismatch(request_id, locked.attempt, attempt)

    for result in results:
        DeletionProof.objects.get_or_create(
            request=locked,
            system=result["system"],
            object=result["object"],
            attempt=attempt,
            defaults={
                "organization_id": locked.organization_id,
                "found": result["found"],
                "deleted": result["deleted"],
                "remaining": result["remaining"],
                "response_sha256": result["response_sha256"],
            },
        )

    if not results or any(_failed(result) for result in results):
        locked = transition(locked, Status.ERROR, Actor.SYSTEM, "A system still holds data.")
        return ProofOutcome(locked)

    locked = transition(locked, Status.DELETED, Actor.SYSTEM, "Every system reports 0 remaining.")
    locked.certificate_token = secrets.token_urlsafe(32)
    locked.certificate_sha256 = certificate_sha256(build_certificate(locked))
    locked.save(update_fields=["certificate_token", "certificate_sha256", "updated_at"])
    locked = transition(locked, Status.PROOF_STORED, Actor.SYSTEM, "Proof and certificate stored.")
    return ProofOutcome(locked)


def certificate_path(request: DeletionRequest) -> str | None:
    """Public path of the certificate page, or None before a certificate exists."""
    if not request.certificate_token:
        return None
    return CERTIFICATE_PATH.format(token=request.certificate_token)


# --- Closure: registry entry and anonymization ---

# Status a request must have to be closed, and the mail that must already be logged.
_CLOSABLE = {
    Status.PROOF_STORED: (MailType.CONFIRMATION, RegistryEntry.Outcome.DELETED),
    Status.REJECTED: (MailType.REFUSAL, RegistryEntry.Outcome.REJECTED),
}


class MailNotLogged(Exception):
    """close/ came before the confirmation or refusal mail was logged. The API answers 409."""

    def __init__(self, request_id: int, status: str, mail_type: str) -> None:
        self.request_id = request_id
        self.status = status
        self.mail_type = mail_type
        super().__init__(f"Request #{request_id} cannot be closed before the {mail_type} mail.")


def email_hash(email: str) -> str:
    """HMAC-SHA256 of the normalized email with the server key, as 64 hex characters.

    A plain SHA-256 of an email can be reversed by hashing a list of known addresses;
    without the key, this one cannot. Only with DEBUG on may it fall back to SECRET_KEY;
    the `proofs.E001` system check stops a production start without the key.
    """
    if not settings.NEMI_HASH_KEY and not settings.DEBUG:
        raise ImproperlyConfigured("NEMI_HASH_KEY is not set.")
    key = (settings.NEMI_HASH_KEY or settings.SECRET_KEY).encode()
    return hmac.new(key, email.strip().lower().encode(), hashlib.sha256).hexdigest()


def _neutral_summary(outcome: str, systems: list[str]) -> str:
    if outcome == RegistryEntry.Outcome.DELETED:
        where = ", ".join(systems) if systems else "no system"
        return f"Erasure request closed: data deleted in {where}."
    return "Erasure request closed: rejected by the DPO."


@transaction.atomic
def close_request(request: DeletionRequest | int) -> DeletionRequest:
    """Close a request once its last mail is logged: registry entry, anonymization, closed.

    proof_stored needs the confirmation mail, rejected the refusal mail. The registry entry is
    written first, from the data still in clear. Then every field that can hold personal data
    is emptied or replaced: names and free texts are cleared, the email becomes its HMAC.
    The Gmail ids are kept: they hold no name and stop a replayed intake from creating the
    request again. Closing a closed request changes nothing.
    """
    request_id = request if isinstance(request, int) else request.pk
    locked = DeletionRequest.objects.select_for_update().get(pk=request_id)
    if locked.status == Status.CLOSED:
        return locked
    if locked.status not in _CLOSABLE:
        raise TransitionNotAllowed(request_id, locked.status, Status.CLOSED)
    mail_type, outcome = _CLOSABLE[locked.status]
    if not MailLog.objects.filter(request=locked, mail_type=mail_type).exists():
        raise MailNotLogged(request_id, locked.status, mail_type)

    closed_at = timezone.now()
    systems: list[str] = []
    if outcome == RegistryEntry.Outcome.DELETED:
        systems = sorted(
            set(
                DeletionProof.objects.filter(request=locked, attempt=locked.attempt).values_list(
                    "system", flat=True
                )
            )
        )
    hashed_email = email_hash(locked.sender_email)
    RegistryEntry.objects.get_or_create(
        request=locked,
        defaults={
            "organization_id": locked.organization_id,
            "email_sha256": hashed_email,
            "request_type": locked.ai_type or RequestType.ERASURE,
            "systems": systems,
            "received_at": locked.received_at,
            "closed_at": closed_at,
            "outcome": outcome,
            "days_to_close": max((closed_at - locked.received_at).days, 0),
            "certificate_sha256": locked.certificate_sha256,
        },
    )

    locked.sender_email = hashed_email
    locked.first_name = ""
    locked.last_name = ""
    locked.raw_text = ""
    locked.ai_reason = ""
    locked.ai_summary = _neutral_summary(outcome, systems)
    locked.decision_reason = ""
    locked.anonymized_at = closed_at
    locked.save(
        update_fields=[
            "sender_email",
            "first_name",
            "last_name",
            "raw_text",
            "ai_reason",
            "ai_summary",
            "decision_reason",
            "anonymized_at",
            "updated_at",
        ]
    )
    # Notes can be free text sent through the internal API: the timeline keeps only the moves.
    RequestEvent.objects.filter(request=locked).exclude(note="").update(note="")
    return transition(locked, Status.CLOSED, Actor.SYSTEM, "Closed and anonymized.")
