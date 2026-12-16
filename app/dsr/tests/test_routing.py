"""Routing rules after the lookup, in the contract's order."""

import pytest

from dsr.models import DeletionRequest, RequestType, Status
from dsr.routing import route_after_lookup


def _request(**ai) -> DeletionRequest:
    values = {
        "ai_type": RequestType.ERASURE,
        "ai_confidence": 0.95,
        "ai_third_party": False,
        "ai_injection_suspected": False,
    }
    values.update(ai)
    return DeletionRequest(**values)


def _result(system: str, obj: str, found: int, error: str | None = None) -> dict:
    return {
        "system": system,
        "object": obj,
        "found": found,
        "deleted": 0,
        "remaining": found,
        "response_sha256": "a" * 64,
        "error": error,
    }


FOUND_ONCE = [
    _result("supabase", "customers", 1),
    _result("supabase", "orders", 3),
    _result("supabase", "newsletter_subscriptions", 1),
    _result("hubspot", "contact", 1),
]


def test_clean_erasure_found_once_goes_to_validation() -> None:
    assert route_after_lookup(_request(), FOUND_ONCE) == Status.PENDING_VALIDATION


@pytest.mark.parametrize(
    "ai",
    [
        {"ai_type": RequestType.OTHER_RIGHT},
        {"ai_third_party": True},
        {"ai_injection_suspected": True},
        {"ai_confidence": 0.69},
        {"ai_confidence": None},
    ],
    ids=["other_right", "third_party", "injection", "low_confidence", "no_confidence"],
)
def test_review_cases(ai: dict) -> None:
    assert route_after_lookup(_request(**ai), FOUND_ONCE) == Status.NEEDS_REVIEW


def test_confidence_of_exactly_0_7_is_enough() -> None:
    assert route_after_lookup(_request(ai_confidence=0.7), FOUND_ONCE) == Status.PENDING_VALIDATION


def test_not_found_anywhere_needs_info() -> None:
    results = [_result("supabase", "customers", 0), _result("hubspot", "contact", 0)]

    assert route_after_lookup(_request(), results) == Status.NEEDS_INFO


def test_no_results_at_all_needs_info() -> None:
    assert route_after_lookup(_request(), []) == Status.NEEDS_INFO


@pytest.mark.parametrize(
    "duplicate",
    [_result("supabase", "customers", 2), _result("hubspot", "contact", 2)],
    ids=["two_customers", "two_contacts"],
)
def test_identity_found_twice_needs_info(duplicate: dict) -> None:
    others = [
        r
        for r in FOUND_ONCE
        if (r["system"], r["object"]) != (duplicate["system"], duplicate["object"])
    ]

    assert route_after_lookup(_request(), [*others, duplicate]) == Status.NEEDS_INFO


def test_several_orders_are_not_a_duplicate() -> None:
    results = [_result("supabase", "customers", 1), _result("supabase", "orders", 5)]

    assert route_after_lookup(_request(), results) == Status.PENDING_VALIDATION


def test_found_only_in_the_external_crm_is_enough() -> None:
    results = [_result("supabase", "customers", 0), _result("airtable", "contacts", 1)]

    assert route_after_lookup(_request(), results) == Status.PENDING_VALIDATION


def test_review_wins_over_needs_info() -> None:
    assert route_after_lookup(_request(ai_third_party=True), []) == Status.NEEDS_REVIEW


def test_connector_error_does_not_change_the_route() -> None:
    results = [*FOUND_ONCE, _result("airtable", "contacts", 0, error="timeout")]

    assert route_after_lookup(_request(), results) == Status.PENDING_VALIDATION
