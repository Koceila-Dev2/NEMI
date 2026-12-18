"""Compare the requests the test emails produced with their expected status (ALL2, K11)."""

import csv
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db.models import Q

from dashboard import demo
from dsr.models import DeletionRequest
from organizations.models import Organization
from proofs.services import email_hash

EXPECTED_CSV = Path(settings.REPO_ROOT) / "tests" / "mails" / "expected.csv"


def match_request(organization: Organization, sender: str) -> tuple[DeletionRequest | None, int]:
    """The latest request of this sender, and how many there are. A closed request keeps only
    the keyed hash of its sender, so both forms are looked up. Showcase requests are ignored."""
    sender = sender.strip().lower()
    requests = (
        DeletionRequest.objects.for_organization(organization)
        .exclude(external_id__startswith=demo.SHOWCASE_PREFIX)
        .filter(Q(sender_email__iexact=sender) | Q(sender_email=email_hash(sender)))
        .order_by("-received_at", "-pk")
    )
    return requests.first(), requests.count()


def report_rows(organization: Organization, expected: list[dict[str, str]]) -> list[dict[str, Any]]:
    """One row per test email: expected status, current status, and whether it was reached.

    A request that went further (a valid request approved, then closed) passed through its
    expected status: its events say so.
    """
    rows = []
    for line in expected:
        request, count = match_request(organization, line["sender"])
        reached = False
        current = "not received"
        if request is not None:
            current = request.status
            reached = (
                request.status == line["expected_status"]
                or request.events.filter(to_status=line["expected_status"]).exists()
            )
        rows.append(
            {
                "file": line["file"],
                "case": line["case"],
                "expected": line["expected_status"],
                "current": current,
                "requests": count,
                "ok": reached,
            }
        )
    return rows


class Command(BaseCommand):
    help = (
        "Compare the requests created from the 20 test emails with tests/mails/expected.csv "
        "and print the result as a Markdown table, ready for the README. Reads only."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--org", default=demo.DEMO_SLUG, help="Organization slug.")
        parser.add_argument(
            "--csv", dest="csv_path", default=str(EXPECTED_CSV), help="Expected statuses."
        )

    def handle(self, *args: Any, org: str, csv_path: str, **options: Any) -> None:
        organization = Organization.objects.filter(slug=org).first()
        if organization is None:
            raise CommandError(f"No organization {org!r}.")
        with open(csv_path, encoding="utf-8", newline="") as file:
            expected = list(csv.DictReader(file))
        rows = report_rows(organization, expected)

        self.stdout.write("| Email | Case | Expected | Now | OK |")
        self.stdout.write("| --- | --- | --- | --- | --- |")
        for row in rows:
            now = row["current"] + (f" ({row['requests']} requests)" if row["requests"] > 1 else "")
            mark = "yes" if row["ok"] else "**no**"
            self.stdout.write(
                f"| {row['file']} | {row['case']} | {row['expected']} | {now} | {mark} |"
            )
        passed = sum(row["ok"] for row in rows)
        self.stdout.write(f"\n{passed} of {len(rows)} at the expected status.")
