"""Client for the public API Recherche d'entreprises (INSEE Sirene data).

Docs: https://recherche-entreprises.api.gouv.fr/docs/
No key needed. The API allows about 7 requests per second.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

import requests

BASE_URL = "https://recherche-entreprises.api.gouv.fr/search"
MAX_PER_PAGE = 25
MIN_DELAY_SECONDS = 0.15


def search(params: dict[str, Any], page: int = 1, per_page: int = MAX_PER_PAGE) -> dict[str, Any]:
    """Return one page of results for the given search filters."""
    query = {**params, "page": page, "per_page": per_page}
    response = requests.get(BASE_URL, params=query, timeout=30)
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
        time.sleep(MIN_DELAY_SECONDS)
