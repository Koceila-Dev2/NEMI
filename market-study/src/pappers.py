"""Client for the Pappers API, with a disk cache to save paid credits.

Docs: https://www.pappers.fr/api/documentation
Each call costs credits: a company already in the cache is never requested again.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

BASE_URL = "https://api.pappers.fr/v2"
CACHE_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "pappers"


def _api_key() -> str:
    load_dotenv()
    key = os.getenv("PAPPERS_API_KEY")
    if not key:
        raise RuntimeError("PAPPERS_API_KEY is missing: copy .env.example to .env and fill it in.")
    return key


def get_company(siren: str, refresh: bool = False) -> dict[str, Any]:
    """Return the Pappers record of a company (accounts included), from cache when possible."""
    cache_file = CACHE_DIR / f"{siren}.json"
    if cache_file.exists() and not refresh:
        return json.loads(cache_file.read_text(encoding="utf-8"))

    response = requests.get(
        f"{BASE_URL}/entreprise",
        params={"siren": siren},
        headers={"api-key": _api_key()},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def latest_accounts(company: dict[str, Any]) -> dict[str, Any] | None:
    """Return the most recent published financial year of a Pappers record, if any."""
    finances = company.get("finances") or []
    return max(finances, key=lambda year: year.get("annee", 0), default=None)
