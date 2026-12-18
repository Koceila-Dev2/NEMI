"""Constraints of deletion proofs and the registry."""

from datetime import UTC, datetime

import pytest
from django.db import IntegrityError

from connectors.models import System
from dsr.models import DeletionRequest, RequestType
from proofs.models import DeletionProof, RegistryEntry

pytestmark = pytest.mark.django_db


def _proof(request: DeletionRequest, attempt: int) -> DeletionProof:
    return DeletionProof.objects.create(
        organization=request.organization,
        request=request,
        attempt=attempt,
        system=System.SUPABASE,
        object="customers",
        found=1,
        deleted=1,
        remaining=0,
        response_sha256="a" * 64,
    )


def test_one_proof_per_object_and_attempt(deletion_request: DeletionRequest) -> None:
    _proof(deletion_request, attempt=1)

    with pytest.raises(IntegrityError):
        _proof(deletion_request, attempt=1)


def test_a_retry_gets_its_own_proof(deletion_request: DeletionRequest) -> None:
    _proof(deletion_request, attempt=1)
    _proof(deletion_request, attempt=2)

    assert deletion_request.proofs.count() == 2


def test_one_registry_entry_per_request(deletion_request: DeletionRequest) -> None:
    values = {
        "organization": deletion_request.organization,
        "request": deletion_request,
        "email_sha256": "b" * 64,
        "request_type": RequestType.ERASURE,
        "systems": ["supabase", "hubspot"],
        "received_at": deletion_request.received_at,
        "closed_at": datetime(2026, 12, 3, tzinfo=UTC),
        "outcome": RegistryEntry.Outcome.DELETED,
        "days_to_close": 2,
    }
    RegistryEntry.objects.create(**values)

    with pytest.raises(IntegrityError):
        RegistryEntry.objects.create(**values)
