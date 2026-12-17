"""Deletion proofs and the erasure certificate. No personal data is stored or certified."""

import hashlib
import json
import secrets
from dataclasses import dataclass
from typing import Any

from django.db import transaction

from dsr.models import Actor, DeletionRequest, RequestEvent, Status
from dsr.services import TransitionNotAllowed, transition
from proofs.models import DeletionProof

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
