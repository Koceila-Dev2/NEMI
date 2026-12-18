"""Reset the demo organization in NEMI before a demo: no request left but the answered history."""

from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from dashboard import demo


class Command(BaseCommand):
    help = (
        "Delete every request of demo-shop (from n8n or the showcase), then add back the "
        "answered showcase requests, so the register has history and nothing waits for the DPO. "
        "Users, connectors and settings stay. demo/reset.py runs it with the client's tools."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--empty", action="store_true", help="Leave the organization without any request."
        )
        parser.add_argument("--yes", action="store_true", help="Do not ask for confirmation.")

    def handle(self, *args: Any, empty: bool, yes: bool, **options: Any) -> None:
        organization = demo.ensure_organization()
        if not yes:
            answer = input(f"Delete every request of {organization.slug}? Type 'reset': ")
            if answer.strip() != "reset":
                raise CommandError("Nothing deleted.")
        deleted = demo.purge_requests(organization)
        created = 0
        if not empty:
            dpo = demo.organization_dpo(organization)
            created = demo.seed_showcase(organization, dpo, history_only=True)
        self.stdout.write(
            self.style.SUCCESS(
                f"{organization.slug}: {deleted} requests deleted, {created} answered "
                "showcase requests added."
            )
        )
