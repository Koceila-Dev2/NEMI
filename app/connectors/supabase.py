"""Connector for the client's Supabase database (client-demo): find and erase one person.

It connects with `CLIENT_DEMO_DATABASE_URL`, outside Django's DATABASES, as the least-privilege
`nemi_connector` role (docs/supabase.md). Results follow the contract's ConnectorResult format;
`response_sha256` hashes row ids only, never personal data.
"""

import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from django.conf import settings

SYSTEM = "supabase"
SCHEMA = "crm"
CUSTOMERS = "customers"
# Children first: the order in which an erasure deletes, since no foreign key cascades.
CHILDREN = ("newsletter_subscriptions", "orders")
OBJECTS = (CUSTOMERS, "orders", "newsletter_subscriptions")
DUPLICATE_ERROR = "Several customer records match this email: nothing was deleted."
TIMEOUT_SECONDS = 10


class ConnectorUnavailable(Exception):
    """The client database is not configured or cannot be reached. The API answers 503."""


@contextmanager
def _connect(url: str | None = None) -> Iterator[psycopg.Connection]:
    url = url if url is not None else settings.CLIENT_DEMO_DATABASE_URL
    if not url:
        raise ConnectorUnavailable("CLIENT_DEMO_DATABASE_URL is not set.")
    options: dict[str, Any] = {
        "connect_timeout": TIMEOUT_SECONDS,
        "options": f"-c statement_timeout={TIMEOUT_SECONDS * 1000}",
    }
    if "sslmode=" not in url:
        options["sslmode"] = settings.CLIENT_DEMO_DATABASE_SSLMODE
    try:
        connection = psycopg.connect(url, **options)
    except psycopg.Error as exc:
        raise ConnectorUnavailable(
            f"Cannot connect to the client database: {type(exc).__name__}"
        ) from exc
    try:
        yield connection
    finally:
        connection.close()


def _hash(action: str, table: str, ids: list[int]) -> str:
    payload = json.dumps(
        {"action": action, "object": table, "ids": sorted(ids)}, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def _result(table: str, found: int, deleted: int, remaining: int, digest: str, error=None) -> dict:
    return {
        "system": SYSTEM,
        "object": table,
        "found": found,
        "deleted": deleted,
        "remaining": remaining,
        "response_sha256": digest,
        "error": error,
    }


def _ids(cursor: psycopg.Cursor, table: str, email: str) -> list[int]:
    if table == CUSTOMERS:
        query = f"select id from {SCHEMA}.customers where lower(email) = lower(%s)"
    else:
        query = (
            f"select t.id from {SCHEMA}.{table} t "
            f"join {SCHEMA}.customers c on c.id = t.customer_id "
            f"where lower(c.email) = lower(%s)"
        )
    cursor.execute(query, (email,))
    return [row[0] for row in cursor.fetchall()]


def find(email: str, *, url: str | None = None) -> list[dict]:
    """Rows of each table that belong to `email`. Find mode: deleted = 0, remaining = found."""
    try:
        with _connect(url) as connection, connection.transaction(), connection.cursor() as cursor:
            cursor.execute("set transaction read only")
            found = {table: _ids(cursor, table, email) for table in OBJECTS}
    except psycopg.Error as exc:
        raise ConnectorUnavailable(f"Lookup failed: {type(exc).__name__}") from exc
    return [
        _result(table, len(ids), 0, len(ids), _hash("find", table, ids))
        for table, ids in found.items()
    ]


def delete(email: str, *, url: str | None = None) -> list[dict]:
    """Erase every row of `email`, children first, in one transaction, then count again.

    Several customer records for one email is the duplicate case: nothing is deleted and the
    customers line carries an error. A replay finds nothing left: all counts are 0, no error.
    No `select ... for update`: it needs UPDATE, which the connector role does not have. The
    DELETE statements lock the rows themselves, so a concurrent erasure deletes nothing twice.
    """
    try:
        with _connect(url) as connection, connection.transaction(), connection.cursor() as cursor:
            found = {table: _ids(cursor, table, email) for table in OBJECTS}
            customer_ids = found[CUSTOMERS]

            if len(customer_ids) > 1:
                return [
                    _result(
                        table,
                        len(found[table]),
                        0,
                        len(found[table]),
                        _hash("delete", table, []),
                        DUPLICATE_ERROR if table == CUSTOMERS else None,
                    )
                    for table in OBJECTS
                ]

            deleted: dict[str, list[int]] = {}
            for table in CHILDREN:
                cursor.execute(
                    f"delete from {SCHEMA}.{table} where customer_id = any(%s) returning id",
                    (customer_ids,),
                )
                deleted[table] = [row[0] for row in cursor.fetchall()]
            cursor.execute(
                f"delete from {SCHEMA}.customers where id = any(%s) returning id", (customer_ids,)
            )
            deleted[CUSTOMERS] = [row[0] for row in cursor.fetchall()]
            remaining = {table: len(_ids(cursor, table, email)) for table in OBJECTS}
    except psycopg.Error as exc:
        raise ConnectorUnavailable(f"Erasure failed: {type(exc).__name__}") from exc

    return [
        _result(
            table,
            len(found[table]),
            len(deleted[table]),
            remaining[table],
            _hash("delete", table, deleted[table]),
        )
        for table in OBJECTS
    ]
