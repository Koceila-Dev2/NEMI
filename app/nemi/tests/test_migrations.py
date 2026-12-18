"""Migrations are complete and reversible."""

import pytest
from django.core.management import call_command

NEMI_APPS = ["proofs", "dsr", "connectors", "api", "organizations"]


@pytest.mark.django_db
def test_no_missing_migrations() -> None:
    call_command("makemigrations", "--check", "--dry-run", verbosity=0)


@pytest.mark.django_db(transaction=True)
def test_migrations_can_be_unapplied_and_reapplied() -> None:
    for app in NEMI_APPS:
        call_command("migrate", app, "zero", verbosity=0)
    call_command("migrate", verbosity=0)
