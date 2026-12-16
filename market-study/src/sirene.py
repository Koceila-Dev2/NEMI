"""Client for the public API Recherche d'entreprises (INSEE Sirene data).

Docs: https://recherche-entreprises.api.gouv.fr/docs/
No key needed. The API allows about 7 requests per second.

Every query runs in minimal mode and only asks for company-level fields
(head office, finances): officers' names are never requested.
"""

from __future__ import annotations

import time
from collections.abc import Iterable, Iterator
from typing import Any

import pandas as pd
import requests

BASE_URL = "https://recherche-entreprises.api.gouv.fr/search"
MAX_PER_PAGE = 25
MIN_DELAY_SECONDS = 0.15
MAX_RETRIES = 5
RESULTS_CAP = 10_000  # the API never reports more than this many results

# Sirene headcount bands (tranche_effectif_salarie), checked on 2026-12-16 against
# https://github.com/annuaire-entreprises-data-gouv-fr/search-api/blob/main/app/labels/tranches-effectifs.json
HEADCOUNT_BANDS = {
    "NN": "Non-employer",
    "00": "0 employees",
    "01": "1-2",
    "02": "3-5",
    "03": "6-9",
    "11": "10-19",
    "12": "20-49",
    "21": "50-99",
    "22": "100-199",
    "31": "200-249",
    "32": "250-499",
    "41": "500-999",
    "42": "1,000-1,999",
    "51": "2,000-4,999",
    "52": "5,000-9,999",
    "53": "10,000+",
}

SIZE_SEGMENTS = {
    "10-49": ["11", "12"],
    "50-249": ["21", "22", "31"],
}

DEFAULT_FIELDS = {"minimal": "true", "include": "siege,finances"}


def search(params: dict[str, Any], page: int = 1, per_page: int = MAX_PER_PAGE) -> dict[str, Any]:
    """Return one page of results for the given search filters."""
    query = {**DEFAULT_FIELDS, **params, "page": page, "per_page": per_page}
    for attempt in range(MAX_RETRIES):
        response = requests.get(BASE_URL, params=query, timeout=30)
        if response.status_code != 429:
            response.raise_for_status()
            time.sleep(MIN_DELAY_SECONDS)
            return response.json()
        time.sleep(2**attempt)
    response.raise_for_status()
    return response.json()


def count(params: dict[str, Any]) -> int:
    """Return the number of companies matching the filters, without paging."""
    return int(search(params, per_page=1)["total_results"])


def iter_companies(params: dict[str, Any], max_pages: int | None = None) -> Iterator[dict[str, Any]]:
    """Yield every company matching the filters, page by page."""
    page = 1
    while True:
        payload = search(params, page=page)
        yield from payload["results"]
        if page >= payload["total_pages"] or (max_pages and page >= max_pages):
            return
        page += 1


def count_by_naf_and_band(naf_codes: Iterable[str], bands: Iterable[str]) -> pd.DataFrame:
    """Count active legal units for each NAF code and headcount band.

    The API caps total_results at 10,000: a count that reaches the cap is not exact,
    so it raises instead of returning a wrong number.
    """
    bands = list(bands)
    rows = []
    for code in naf_codes:
        row: dict[str, Any] = {"naf_code": code}
        for band in bands:
            params = {"activite_principale": code, "etat_administratif": "A", "tranche_effectif_salarie": band}
            value = count(params)
            if value >= RESULTS_CAP:
                raise ValueError(f"Count for {code} band {band} hits the API cap: split the query.")
            row[f"band_{band}"] = value
        rows.append(row)
    return pd.DataFrame(rows)
