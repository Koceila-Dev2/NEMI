"""The Supabase connector finds and erases exactly one person, and nobody else."""

import threading

import psycopg
import pytest

from connectors import supabase
from connectors.tests.conftest import count, ids

OBJECTS = ["customers", "orders", "newsletter_subscriptions"]


def _counts(results: list[dict]) -> dict[str, tuple[int, int, int]]:
    assert [r["object"] for r in results] == OBJECTS
    assert all(r["system"] == "supabase" for r in results)
    return {r["object"]: (r["found"], r["deleted"], r["remaining"]) for r in results}


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        (
            "camille.martin@example.com",
            {"customers": 1, "orders": 2, "newsletter_subscriptions": 1},
        ),
        ("emma.dubois@example.com", {"customers": 1, "orders": 3, "newsletter_subscriptions": 0}),
        ("hugo.thomas@example.com", {"customers": 1, "orders": 0, "newsletter_subscriptions": 1}),
        ("julien.moreau@example.com", {"customers": 2, "orders": 2, "newsletter_subscriptions": 1}),
        ("kevin.nguyen@example.com", {"customers": 0, "orders": 0, "newsletter_subscriptions": 0}),
    ],
)
def test_find_counts_each_table(client_demo: str, email: str, expected: dict) -> None:
    results = supabase.find(email, url=client_demo)

    assert _counts(results) == {t: (n, 0, n) for t, n in expected.items()}
    assert all(r["error"] is None and len(r["response_sha256"]) == 64 for r in results)
    assert count("customers") == 6


def test_find_ignores_case(client_demo: str) -> None:
    results = supabase.find("Camille.MARTIN@Example.com", url=client_demo)

    assert _counts(results)["customers"] == (1, 0, 1)


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        (
            "camille.martin@example.com",
            {"customers": 1, "orders": 2, "newsletter_subscriptions": 1},
        ),
        ("emma.dubois@example.com", {"customers": 1, "orders": 3, "newsletter_subscriptions": 0}),
        ("hugo.thomas@example.com", {"customers": 1, "orders": 0, "newsletter_subscriptions": 1}),
    ],
)
def test_delete_erases_the_person_only(client_demo: str, email: str, expected: dict) -> None:
    results = supabase.delete(email, url=client_demo)

    assert _counts(results) == {t: (n, n, 0) for t, n in expected.items()}
    assert all(r["error"] is None for r in results)
    assert count("customers") == 5
    assert (
        6 in ids("customers")
        and {8, 9} <= set(ids("orders"))
        and 4 in ids("newsletter_subscriptions")
    )


def test_delete_of_a_duplicate_deletes_nothing(client_demo: str) -> None:
    results = supabase.delete("julien.moreau@example.com", url=client_demo)

    assert _counts(results) == {
        "customers": (2, 0, 2),
        "orders": (2, 0, 2),
        "newsletter_subscriptions": (1, 0, 1),
    }
    assert results[0]["error"] == supabase.DUPLICATE_ERROR
    assert (count("customers"), count("orders"), count("newsletter_subscriptions")) == (6, 9, 4)


def test_replaying_a_delete_does_nothing(client_demo: str) -> None:
    first = supabase.delete("camille.martin@example.com", url=client_demo)
    again = supabase.delete("camille.martin@example.com", url=client_demo)

    assert _counts(again) == {t: (0, 0, 0) for t in OBJECTS}
    assert all(r["error"] is None for r in again)
    assert first[0]["response_sha256"] != again[0]["response_sha256"]
    assert count("customers") == 5


def test_hash_has_no_personal_data(client_demo: str) -> None:
    results = supabase.find("camille.martin@example.com", url=client_demo)

    assert "camille" not in repr(results).lower()
    assert results == supabase.find("camille.martin@example.com", url=client_demo)


def test_two_simultaneous_deletes_erase_once(client_demo: str) -> None:
    outcomes: list[list[dict]] = []

    def run() -> None:
        outcomes.append(supabase.delete("emma.dubois@example.com", url=client_demo))

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    deleted_orders = sorted(_counts(o)["orders"][1] for o in outcomes)
    assert deleted_orders == [0, 3]
    assert count("orders") == 6


def test_connector_role_cannot_write_or_read_elsewhere(client_demo: str) -> None:
    with psycopg.connect(client_demo) as connection:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute(
                "insert into crm.customers (email, first_name, last_name) "
                "values ('x@example.com', 'X', 'Y')"
            )
    with psycopg.connect(client_demo) as connection:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute("update crm.customers set first_name = 'X'")


def test_unreachable_database_raises(client_demo: str) -> None:
    with pytest.raises(supabase.ConnectorUnavailable):
        supabase.find("a@example.com", url="postgresql://nobody:x@127.0.0.1:1/none?sslmode=disable")


def test_missing_url_raises(settings) -> None:
    settings.CLIENT_DEMO_DATABASE_URL = ""

    with pytest.raises(supabase.ConnectorUnavailable):
        supabase.delete("a@example.com")
