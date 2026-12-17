"""Fill the demo organization with showcase requests, for the DPO pages and the video."""

from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from dashboard import demo


class Command(BaseCommand):
    help = (
        "Create the demo organization (demo-shop), its connected tools and ten showcase "
        "requests in every state. Can be replayed: existing rows are kept. Sends no webhook "
        "and deletes nothing in the client's tools."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dpo",
            metavar="EMAIL",
            help="Give this account (created without a password if missing) access as DPO.",
        )
        parser.add_argument(
            "--clear", action="store_true", help="Delete the showcase requests instead."
        )

    def handle(self, *args: Any, dpo: str | None, clear: bool, **options: Any) -> None:
        organization = demo.ensure_organization(dpo or "")
        if clear:
            count = demo.clear_showcase(organization)
            self.stdout.write(f"{count} showcase requests deleted from {organization.slug}.")
            return

        user = None
        if dpo:
            user, created = demo.ensure_dpo(organization, dpo)
            if created:
                self.stdout.write(
                    f"Account {user.username} created without a password. Set one with:\n"
                    f"  python app/manage.py changepassword {user.username}"
                )
        count = demo.seed_showcase(organization, user)
        self.stdout.write(
            self.style.SUCCESS(f"{organization.slug}: {count} showcase requests created.")
        )
