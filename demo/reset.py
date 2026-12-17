"""Reset the whole demo before a run: client-demo, Airtable and the demo organization in NEMI.

1. client-demo: replays client_demo/seed.sql (the 20 personas), then, with --jury, adds the
   jury's own customer record, two orders and a newsletter subscription, so their request
   finds 4 occurrences (3 tables in Supabase, 1 contact in Airtable).
2. Airtable: resets the Contacts table to the same people (airtable_seed.py), jury included.
3. NEMI: runs `manage.py reset_demo --yes` (every demo request deleted, answered history back),
   when DATABASE_URL is set, which `railway run` does.

Every step can be replayed and leaves the same state. Takes a few seconds.

Usage, from the repository root, on a network that lets Postgres through (4G, not the school
Wi-Fi, which blocks ports 5432 and 6543):
    railway run -s NEMI -e production -- uv run python demo/reset.py --jury jury@example.org
    uv run python demo/reset.py --jury jury@example.org --name "Alex Martin" --skip-nemi
    uv run python demo/reset.py --jury jury@example.org --dry-run   # no change, no call

Environment, from the shell or from .env at the repository root:
    CLIENT_DEMO_ADMIN_DATABASE_URL   `postgres` role of client-demo (seed only, never the app)
    AIRTABLE_TOKEN, AIRTABLE_BASE_ID, AIRTABLE_TABLE_ID   see airtable_seed.py
    DATABASE_URL, SECRET_KEY, NEMI_HASH_KEY, DEBUG   NEMI's own settings, for step 3
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psycopg
from airtable_seed import (
    SEED_SQL,
    AirtableError,
    AirtableTable,
    Customer,
    load_customers,
    load_env_file,
    reset_contacts,
)

REPO_DIR = Path(__file__).resolve().parent.parent
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# The jury's record in client-demo: a regular customer with two orders and the newsletter.
JURY_CITY = "Paris"
JURY_CREATED_AT = "2025-09-18 10:00:00+00"
JURY_ORDERS = (
    ("ORD-2025-0901", "2025-09-18 10:12:00+00", 3990, "delivered"),
    ("ORD-2025-0977", "2025-11-28 18:40:00+00", 8450, "shipped"),
)
JURY_ADDRESS = "1 place de la République, 75003 Paris"
JURY_NEWSLETTER = ("weekly_deals", "2025-09-18 10:13:00+00")


def jury_customer(email: str, name: str | None) -> Customer:
    """The jury's customer record. Without --name, the name comes from the address."""
    email = email.strip().lower()
    if not EMAIL.match(email):
        raise ValueError(f"Not an email address: {email!r}")
    if name and name.strip():
        first, _, last = name.strip().partition(" ")
    else:
        parts = [p for p in re.split(r"[._+-]+", email.split("@")[0]) if p.isalpha()]
        first = parts[0].capitalize() if parts else "Jury"
        last = parts[1].capitalize() if len(parts) > 1 else "Member"
    return {
        "email": email,
        "first_name": first.strip(),
        "last_name": last.strip() or "Member",
        "phone": None,
        "city": JURY_CITY,
    }


def reset_client_demo(url: str, jury: Customer | None) -> dict[str, int]:
    """Replay seed.sql, add the jury's records, and return the row count of each table."""
    with psycopg.connect(url, autocommit=True, connect_timeout=15) as conn:
        conn.execute(SEED_SQL.read_text(encoding="utf-8"))
        if jury:
            with conn.transaction():
                exists = conn.execute(
                    "select 1 from crm.customers where email = %s", (jury["email"],)
                ).fetchone()
                if not exists:
                    customer_id = conn.execute(
                        "insert into crm.customers (email, first_name, last_name, phone, city,"
                        " created_at) values (%s, %s, %s, %s, %s, %s) returning id",
                        (
                            jury["email"],
                            jury["first_name"],
                            jury["last_name"],
                            jury["phone"],
                            jury["city"],
                            JURY_CREATED_AT,
                        ),
                    ).fetchone()[0]
                    for reference, ordered_at, total_cents, status in JURY_ORDERS:
                        conn.execute(
                            "insert into crm.orders (customer_id, reference, ordered_at,"
                            " total_cents, currency, status, shipping_address)"
                            " values (%s, %s, %s, %s, 'EUR', %s, %s)",
                            (customer_id, reference, ordered_at, total_cents, status, JURY_ADDRESS),
                        )
                    conn.execute(
                        "insert into crm.newsletter_subscriptions (customer_id, list_name,"
                        " subscribed_at) values (%s, %s, %s)",
                        (customer_id, *JURY_NEWSLETTER),
                    )
        return {
            table: conn.execute(f"select count(*) from crm.{table}").fetchone()[0]  # noqa: S608
            for table in ("customers", "orders", "newsletter_subscriptions")
        }


def reset_nemi() -> int:
    """Run `manage.py reset_demo --yes` with the current environment."""
    command = [sys.executable, str(REPO_DIR / "app" / "manage.py"), "reset_demo", "--yes"]
    return subprocess.run(command, cwd=REPO_DIR, check=False).returncode  # noqa: S603


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jury", metavar="EMAIL", help="add the jury's own customer record")
    parser.add_argument("--name", help='jury\'s first and last name, e.g. "Alex Martin"')
    parser.add_argument("--skip-nemi", action="store_true", help="leave NEMI's requests alone")
    parser.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    args = parser.parse_args()

    try:
        jury = jury_customer(args.jury, args.name) if args.jury else None
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    customers = load_customers() + ([jury] if jury else [])
    run_nemi = not args.skip_nemi

    if args.dry_run:
        if jury:
            print(
                f"Jury: {jury['first_name']} {jury['last_name']}, {len(JURY_ORDERS)} orders,"
                " 1 newsletter subscription, 1 Airtable contact"
            )
        print(f"client-demo: seed.sql then {'the jury record' if jury else 'nothing else'}")
        print(f"Airtable: {len(customers)} contacts")
        print(f"NEMI: {'reset_demo --yes' if run_nemi else 'skipped'}")
        return 0

    load_env_file()
    started = time.monotonic()

    url = os.environ.get("CLIENT_DEMO_ADMIN_DATABASE_URL")
    if not url:
        print("Missing CLIENT_DEMO_ADMIN_DATABASE_URL.", file=sys.stderr)
        return 2
    try:
        counts = reset_client_demo(url, jury)
    except psycopg.OperationalError as exc:
        # The message can quote the connection settings: print only its kind.
        print(
            f"Cannot reach client-demo ({type(exc).__name__}). On the school Wi-Fi, "
            "use a 4G hotspot: ports 5432 and 6543 are blocked.",
            file=sys.stderr,
        )
        return 1
    print(
        f"client-demo: {counts['customers']} customers, {counts['orders']} orders, "
        f"{counts['newsletter_subscriptions']} newsletter subscriptions."
    )

    names = ("AIRTABLE_TOKEN", "AIRTABLE_BASE_ID", "AIRTABLE_TABLE_ID")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        print(f"Missing environment variables: {', '.join(missing)}", file=sys.stderr)
        return 2
    table = AirtableTable(*(os.environ[name] for name in names))
    try:
        reset_contacts(table, customers)
    except AirtableError as exc:
        print(f"Airtable reset failed: {exc}", file=sys.stderr)
        return 1
    print(f"Airtable: {len(customers)} contacts, content checked.")

    if run_nemi:
        if not os.environ.get("DATABASE_URL"):
            print(
                "NEMI not reset: DATABASE_URL is not set. Run this script through "
                "`railway run -s NEMI -e production --`, or run `reset_demo` on Railway.",
                file=sys.stderr,
            )
            return 1
        if reset_nemi() != 0:
            print("NEMI reset failed.", file=sys.stderr)
            return 1

    print(f"Demo reset in {time.monotonic() - started:.0f} s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
