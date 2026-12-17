"""What the DPO dashboard shows: the requests waiting for the DPO, the latest ones, the totals.

Read only, and always within the user's organizations (`for_user`).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.db.models import QuerySet
from django.utils import timezone

from connectors.models import Connector
from dsr.models import FINAL_STATUSES, DeletionRequest, Status
from proofs.models import DeletionProof, RegistryEntry

# Statuses where nothing moves until the DPO acts.
DPO_ACTION_STATUSES = (Status.PENDING_VALIDATION, Status.NEEDS_REVIEW, Status.ERROR)
LATEST_LIMIT = 8


@dataclass(frozen=True)
class Board:
    to_act: list[DeletionRequest]
    latest: list[DeletionRequest]
    overdue: int
    open_requests: int
    tools: list[Connector]


def requests_for(user: Any) -> QuerySet[DeletionRequest]:
    """The user's requests, with what the pages read alongside them."""
    return DeletionRequest.objects.for_user(user).select_related("registry_entry")


def board_for(user: Any, now: datetime | None = None) -> Board:
    """Everything the dashboard shows for this user, in a few queries."""
    now = now or timezone.now()
    requests = requests_for(user)
    open_requests = requests.exclude(status__in=FINAL_STATUSES)
    to_act = list(open_requests.filter(status__in=DPO_ACTION_STATUSES).order_by("due_at", "pk"))
    acting_ids = [request.pk for request in to_act]
    latest = list(requests.exclude(pk__in=acting_ids).order_by("-received_at")[:LATEST_LIMIT])
    tools = list(
        Connector.objects.for_user(user).filter(enabled=True).order_by("system", "organization")
    )
    return Board(
        to_act=to_act,
        latest=latest,
        overdue=open_requests.filter(due_at__lt=now).count(),
        open_requests=open_requests.count(),
        tools=tools,
    )


@dataclass(frozen=True)
class FoundRow:
    """One line of "What NEMI found": a table or object in one tool, before and after."""

    system: str
    object: str
    found: int
    deleted: int | None
    remaining: int | None


def found_rows(request: DeletionRequest, user: Any) -> list[FoundRow]:
    """The lookup results, with the proof of the current attempt next to each when it exists."""
    proofs = {
        (proof.system, proof.object): proof
        for proof in DeletionProof.objects.for_user(user).filter(
            request=request, attempt=request.attempt
        )
    }
    rows = []
    for result in request.occurrences or []:
        proof = proofs.pop((result.get("system"), result.get("object")), None)
        rows.append(
            FoundRow(
                system=result.get("system", ""),
                object=result.get("object", ""),
                found=result.get("found") or 0,
                deleted=proof.deleted if proof else None,
                remaining=proof.remaining if proof else None,
            )
        )
    for proof in proofs.values():  # proved but not in the lookup (found later)
        rows.append(
            FoundRow(proof.system, proof.object, proof.found, proof.deleted, proof.remaining)
        )
    return rows


# Time a DPO spends on one request by hand (estimate used for the compliance counter, J16).
MINUTES_SAVED_PER_REQUEST = 36


@dataclass(frozen=True)
class Register:
    entries: list[RegistryEntry]
    answered: int
    on_time: int
    hours_saved: float

    @property
    def on_time_percent(self) -> int | None:
        return round(100 * self.on_time / self.answered) if self.answered else None


def register_for(user: Any) -> Register:
    """The user's registry entries, newest first, with the compliance totals."""
    entries = list(
        RegistryEntry.objects.for_user(user)
        .select_related("organization", "request")
        .order_by("-closed_at", "-pk")
    )
    on_time = sum(entry.days_to_close <= entry.organization.deadline_days for entry in entries)
    return Register(
        entries=entries,
        answered=len(entries),
        on_time=on_time,
        hours_saved=round(len(entries) * MINUTES_SAVED_PER_REQUEST / 60, 1),
    )
