"""Constraints of stored idempotency keys."""

import pytest
from django.db import IntegrityError

from api.models import IdempotencyKey

pytestmark = pytest.mark.django_db


def test_a_key_is_stored_once_per_endpoint() -> None:
    IdempotencyKey.objects.create(
        key="intake:email:msg-1", endpoint="requests", response_status=201
    )

    with pytest.raises(IntegrityError):
        IdempotencyKey.objects.create(
            key="intake:email:msg-1", endpoint="requests", response_status=200
        )


def test_the_same_key_is_allowed_on_another_endpoint() -> None:
    IdempotencyKey.objects.create(key="k", endpoint="requests", response_status=201)
    IdempotencyKey.objects.create(key="k", endpoint="proofs", response_status=200)

    assert IdempotencyKey.objects.count() == 2
