"""Guards that keep `client-demo` out of Django's migrations."""

from django.conf import settings
from django.test import override_settings

from connectors.checks import check_client_demo_database, shared_database_aliases

NEMI_APP = {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": "postgres",
    "USER": "postgres.nemiref",
    "HOST": "aws-0-eu-west-3.pooler.supabase.com",
    "PORT": 5432,
}
NEMI_APP_URL = (
    "postgresql://postgres.nemiref:secret@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
)
CLIENT_DEMO_URL = "postgresql://nemi_connector:secret@db.demoref.supabase.co:5432/postgres"
CLIENT_DEMO_POOLER_URL = (
    "postgresql://nemi_connector.demoref:secret@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
)


def test_django_only_knows_the_nemi_app_database() -> None:
    assert list(settings.DATABASES) == ["default"]


def test_nothing_shared_when_client_demo_is_not_configured() -> None:
    assert shared_database_aliases({"default": NEMI_APP}, "") == []


def test_nothing_shared_when_client_demo_is_a_separate_project() -> None:
    assert shared_database_aliases({"default": NEMI_APP}, CLIENT_DEMO_URL) == []


def test_two_projects_on_the_same_pooler_are_separate() -> None:
    assert shared_database_aliases({"default": NEMI_APP}, CLIENT_DEMO_POOLER_URL) == []


def test_detects_client_demo_pointing_to_the_nemi_app_database() -> None:
    assert shared_database_aliases({"default": NEMI_APP}, NEMI_APP_URL) == ["default"]


def test_system_check_passes_with_a_separate_client_demo() -> None:
    with override_settings(CLIENT_DEMO_DATABASE_URL=CLIENT_DEMO_URL):
        assert check_client_demo_database() == []
