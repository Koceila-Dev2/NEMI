"""System checks that keep the client's database separate from NEMI's own database."""

from typing import Any

import environ
from django.conf import settings
from django.core.checks import CheckMessage, Error, register


def _database_identity(config: dict[str, Any]) -> tuple[str, str, str, str]:
    """Return what tells two configs apart: host, port, database name and Supabase project.

    Supabase poolers are shared by many projects: the project ref is the suffix of the
    user name (`role.<project-ref>`), so it is part of the identity on a pooler host.
    """
    host = str(config.get("HOST") or "").lower()
    user = str(config.get("USER") or "")
    project_ref = (
        user.split(".", 1)[1] if host.endswith(".pooler.supabase.com") and "." in user else ""
    )
    return (host, str(config.get("PORT") or "5432"), str(config.get("NAME") or ""), project_ref)


def shared_database_aliases(
    databases: dict[str, dict[str, Any]], client_demo_url: str
) -> list[str]:
    """Return the Django database aliases that point to the same database as `client_demo_url`."""
    if not client_demo_url:
        return []
    client_demo = _database_identity(environ.Env.db_url_config(client_demo_url))
    return [
        alias for alias, config in databases.items() if _database_identity(config) == client_demo
    ]


@register()
def check_client_demo_database(app_configs: Any = None, **kwargs: Any) -> list[CheckMessage]:
    """Fail if `client-demo` shares a database with Django, which would get it migrated."""
    errors: list[CheckMessage] = []
    for alias in shared_database_aliases(settings.DATABASES, settings.CLIENT_DEMO_DATABASE_URL):
        errors.append(
            Error(
                f"CLIENT_DEMO_DATABASE_URL points to the same database as DATABASES['{alias}'].",
                hint="client-demo must be a separate Supabase project that Django never migrates.",
                id="connectors.E001",
            )
        )
    return errors
