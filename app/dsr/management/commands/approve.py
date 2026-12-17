"""Approve a request from the command line, as the DPO would from the dashboard."""

from typing import Any

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError, CommandParser

from dsr import decisions
from dsr.models import DeletionRequest
from dsr.services import TransitionNotAllowed


class Command(BaseCommand):
    help = (
        "Approve a pending_validation request and send the execute-deletion webhook to n8n. "
        "For tests of the n8n workflows without the dashboard."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("request_id", type=int)
        parser.add_argument("--user", help="Username recorded as the deciding DPO.")

    def handle(self, *args: Any, request_id: int, user: str | None, **options: Any) -> None:
        dpo = None
        if user:
            try:
                dpo = get_user_model().objects.get_by_natural_key(user)
            except get_user_model().DoesNotExist as error:
                raise CommandError(f"No user named {user}.") from error
        try:
            decision = decisions.approve(request_id, dpo)
        except DeletionRequest.DoesNotExist as error:
            raise CommandError(f"No request #{request_id}.") from error
        except TransitionNotAllowed as error:
            raise CommandError(f"Request #{request_id} is {error.from_status}.") from error

        if decision.changed:
            self.stdout.write(
                f"Request #{request_id} approved, attempt {decision.request.attempt}: "
                "execute-deletion sent."
            )
        else:
            self.stdout.write(f"Request #{request_id} was already approved: nothing sent.")
