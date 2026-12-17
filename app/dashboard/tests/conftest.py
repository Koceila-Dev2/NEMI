"""Fixtures of the DPO pages tests."""

import pytest

DPO_EMAIL = "dpo@example.com"
DPO_PASSWORD = "test-only-password-1"


@pytest.fixture
def dpo(django_user_model):
    """A DPO account: the work email is the username."""
    return django_user_model.objects.create_user(
        username=DPO_EMAIL, email=DPO_EMAIL, password=DPO_PASSWORD, first_name="Dana"
    )


@pytest.fixture
def dpo_client(client, dpo):
    """A test client signed in as the DPO."""
    client.force_login(dpo)
    return client
