"""Reset the Airtable "Contacts" table to the demo customers.

The contacts are read from client_demo/seed.sql, so Airtable and the
client-demo database always hold the same people. Every run deletes all the
records of the table, creates the seeded ones, then checks the result: the end
state is the same each time. If a run stops halfway, run it again.

Usage:
    python demo/airtable_seed.py            # reset the table
    python demo/airtable_seed.py --dry-run  # print the contacts, no API call

Environment, read from the shell or from .env at the repository root:
    AIRTABLE_TOKEN     personal access token with data.records:read,
                       data.records:write and schema.bases:read on the demo base
    AIRTABLE_BASE_ID   app...
    AIRTABLE_TABLE_ID  tbl... (the "Contacts" table)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from itertools import batched
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
SEED_SQL = DEMO_DIR / "client_demo" / "seed.sql"
ENV_FILE = DEMO_DIR.parent / ".env"

API_URL = "https://api.airtable.com/v0"
BATCH_SIZE = 10  # Airtable creates or deletes at most 10 records per request.
REQUEST_INTERVAL = 0.25  # Stays under 5 requests per second per base.
RATE_LIMIT_WAIT = 30  # Airtable blocks a client for 30 seconds after an HTTP 429.

# client-demo column -> (Airtable field name, accepted Airtable field types).
FIELDS: dict[str, tuple[str, tuple[str, ...]]] = {
    "email": ("Email", ("email", "singleLineText")),
    "first_name": ("First name", ("singleLineText",)),
    "last_name": ("Last name", ("singleLineText",)),
    "phone": ("Phone", ("phoneNumber",)),
    "city": ("City", ("singleLineText",)),
}

CUSTOMERS_INSERT = re.compile(
    r"insert into crm\.customers "
    r"\(id, email, first_name, last_name, phone, city, created_at\) values\n"
    r"(.*?);\n",
    re.DOTALL,
)
SQL_TEXT = r"'((?:[^']|'')*)'"
CUSTOMER_ROW = re.compile(
    rf"^\s*\(\d+,\s*{SQL_TEXT},\s*{SQL_TEXT},\s*{SQL_TEXT},"
    rf"\s*(?:null|{SQL_TEXT}),\s*{SQL_TEXT},\s*{SQL_TEXT}\)[,]?$"
)

Customer = dict[str, str | None]


class AirtableError(Exception):
    """An Airtable call failed or the table is not in the expected state."""


def load_customers(seed_sql: Path = SEED_SQL) -> list[Customer]:
    """Return the customers inserted by seed.sql, in seed order."""
    match = CUSTOMERS_INSERT.search(seed_sql.read_text(encoding="utf-8"))
    if match is None:
        raise SystemExit(f"No crm.customers insert found in {seed_sql}")
    customers = []
    for line in match.group(1).splitlines():
        row = CUSTOMER_ROW.match(line)
        if row is None:
            raise SystemExit(f"Unexpected line in the customers insert: {line!r}")
        email, first_name, last_name, phone, city, _created_at = (
            value.replace("''", "'") if value is not None else None for value in row.groups()
        )
        customers.append(
            {
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "phone": phone,
                "city": city,
            }
        )
    return customers


def load_env_file(path: Path = ENV_FILE) -> None:
    """Load KEY=VALUE lines from path, without overriding the shell's variables."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        else:
            # An unquoted value ends where an inline comment starts.
            value = re.split(r"\s+#", value, maxsplit=1)[0]
        os.environ.setdefault(key, value)


def to_fields(customer: Customer) -> dict[str, str]:
    """Map a customer to Airtable fields, leaving empty values out."""
    return {FIELDS[column][0]: value for column, value in customer.items() if value is not None}


class AirtableTable:
    """The few Airtable Web API calls the reset needs, on one table."""

    def __init__(self, token: str, base_id: str, table_id: str) -> None:
        self.token = token
        self.base_id = base_id
        self.table_id = table_id
        self.calls = 0

    def _request(self, method: str, url: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
        )
        for attempt in (1, 2):
            self.calls += 1
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    return json.load(response)
            except urllib.error.HTTPError as exc:
                if exc.code == 429 and attempt == 1:
                    # n8n shares the base's quota: wait out the lockout, then retry once.
                    print(
                        f"Airtable rate limit reached, retrying in {RATE_LIMIT_WAIT} s.",
                        file=sys.stderr,
                    )
                    time.sleep(RATE_LIMIT_WAIT)
                    continue
                detail = exc.read().decode("utf-8", "replace")[:300]
                path = urllib.parse.urlsplit(url).path
                raise AirtableError(f"{method} {path} returned HTTP {exc.code}: {detail}") from None
            except urllib.error.URLError as exc:
                raise AirtableError(f"Cannot reach Airtable: {exc.reason}") from None
            finally:
                time.sleep(REQUEST_INTERVAL)
        raise AssertionError("unreachable: the second attempt returns or raises")

    @property
    def _records_url(self) -> str:
        return f"{API_URL}/{self.base_id}/{self.table_id}"

    def check_schema(self) -> None:
        """Fail unless the table has the expected fields and types."""
        payload = self._request("GET", f"{API_URL}/meta/bases/{self.base_id}/tables")
        table = next((t for t in payload["tables"] if t["id"] == self.table_id), None)
        if table is None:
            raise AirtableError(f"Table {self.table_id} not found in {self.base_id}")
        actual = {field["name"]: field["type"] for field in table["fields"]}
        problems = []
        for name, types in FIELDS.values():
            if name not in actual:
                problems.append(f"missing field {name!r}")
            elif actual[name] not in types:
                problems.append(f"field {name!r} is {actual[name]}, expected {' or '.join(types)}")
        if problems:
            raise AirtableError("Unexpected table structure: " + "; ".join(problems))

    def list_records(self) -> list[dict]:
        """Return every record of the table."""
        records: list[dict] = []
        offset = None
        while True:
            query = {"pageSize": "100"} | ({"offset": offset} if offset else {})
            url = f"{self._records_url}?{urllib.parse.urlencode(query)}"
            payload = self._request("GET", url)
            records.extend(payload["records"])
            offset = payload.get("offset")
            if not offset:
                return records

    def delete_records(self, record_ids: list[str]) -> None:
        """Delete the given records, 10 per request."""
        for batch in batched(record_ids, BATCH_SIZE):
            query = urllib.parse.urlencode([("records[]", rid) for rid in batch])
            self._request("DELETE", f"{self._records_url}?{query}")

    def create_records(self, fields: list[dict[str, str]]) -> None:
        """Create one record per fields mapping, 10 per request, in order."""
        for batch in batched(fields, BATCH_SIZE):
            body = {"records": [{"fields": f} for f in batch]}
            self._request("POST", self._records_url, body)


def reset_contacts(table: AirtableTable, customers: list[Customer]) -> int:
    """Replace every record of the table with the customers.

    Returns the number of records deleted. Raises AirtableError if the table
    content differs from the customers afterwards.
    """
    table.check_schema()
    existing = table.list_records()
    table.delete_records([record["id"] for record in existing])
    expected = [to_fields(customer) for customer in customers]
    table.create_records(expected)

    def fingerprint(rows: list[dict[str, str]]) -> Counter:
        return Counter(tuple(sorted(row.items())) for row in rows)

    after = [record["fields"] for record in table.list_records()]
    if fingerprint(after) != fingerprint(expected):
        raise AirtableError("The table content differs from the seed after the reset")
    return len(existing)


def main() -> int:
    """Run the reset from the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the contacts from seed.sql without calling Airtable",
    )
    args = parser.parse_args()
    customers = load_customers()

    if args.dry_run:
        for customer in customers:
            print(" | ".join(customer[column] or "-" for column in FIELDS))
        distinct = len({customer["email"] for customer in customers})
        print(f"{len(customers)} contacts, {distinct} distinct emails")
        return 0

    load_env_file()
    names = ("AIRTABLE_TOKEN", "AIRTABLE_BASE_ID", "AIRTABLE_TABLE_ID")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        print(f"Missing environment variables: {', '.join(missing)}", file=sys.stderr)
        return 2

    table = AirtableTable(*(os.environ[name] for name in names))
    try:
        deleted = reset_contacts(table, customers)
    except AirtableError as exc:
        print(f"Airtable reset failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Airtable reset: {deleted} records deleted, {len(customers)} created, "
        f"content checked ({table.calls} API calls)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
