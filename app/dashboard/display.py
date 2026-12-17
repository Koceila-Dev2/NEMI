"""How a request is shown to the DPO: status words and colors, time left, masked email.

Presentation only: no query, no state change. The deadline levels follow the alerts of the
contract (orange from day 20 after reception, red from day 27).
"""

from dataclasses import dataclass
from datetime import datetime

from django.utils import timezone

from dsr.models import FINAL_STATUSES, Status
from dsr.services import ORANGE_ALERT_DAY, RED_ALERT_DAY

NEUTRAL = "bg-line-soft text-muted"
PROGRESS = "bg-brand-soft text-action"
WARNING = "bg-warning-soft text-warning"
SUCCESS = "bg-success-soft text-success"
DANGER = "bg-danger-soft text-danger"

# Words a DPO reads, not the internal status names.
STATUS_DISPLAY: dict[str, tuple[str, str]] = {
    Status.RECEIVED: ("Received", NEUTRAL),
    Status.CLASSIFIED: ("Searching", NEUTRAL),
    Status.NEEDS_REVIEW: ("Needs review", WARNING),
    Status.NEEDS_INFO: ("Needs info", WARNING),
    Status.PENDING_VALIDATION: ("To approve", PROGRESS),
    Status.APPROVED: ("Deleting", PROGRESS),
    Status.DELETED: ("Deleted", SUCCESS),
    Status.PROOF_STORED: ("Deleted", SUCCESS),
    Status.ERROR: ("Error", DANGER),
    Status.REJECTED: ("Rejected", DANGER),
    Status.CLOSED: ("Closed", NEUTRAL),
    Status.NOT_APPLICABLE: ("Not applicable", NEUTRAL),
}

# A closed request is shown by how it ended (RegistryEntry.Outcome).
OUTCOME_DISPLAY: dict[str, tuple[str, str]] = {
    "deleted": ("Deleted", SUCCESS),
    "rejected": ("Rejected", DANGER),
}


@dataclass(frozen=True)
class Badge:
    label: str
    css: str


def status_badge(status: str, outcome: str = "") -> Badge:
    """Badge of a status. A closed request with a known outcome shows that outcome."""
    if status == Status.CLOSED and outcome in OUTCOME_DISPLAY:
        return Badge(*OUTCOME_DISPLAY[outcome])
    label, css = STATUS_DISPLAY.get(status, (status.replace("_", " ").capitalize(), NEUTRAL))
    return Badge(label, css)


@dataclass(frozen=True)
class Deadline:
    """Time left to answer. `level` is green, orange or red; `label` reads "12 days left"."""

    days_left: int
    level: str
    label: str
    css: str


DEADLINE_CSS = {"green": SUCCESS, "orange": WARNING, "red": DANGER}


def deadline(
    received_at: datetime, due_at: datetime, status: str, now: datetime | None = None
) -> Deadline | None:
    """Countdown of an open request, or None once the request is final."""
    if status in FINAL_STATUSES:
        return None
    now = now or timezone.now()
    age_days = (now - received_at).days
    if age_days >= RED_ALERT_DAY:
        level = "red"
    elif age_days >= ORANGE_ALERT_DAY:
        level = "orange"
    else:
        level = "green"

    # Whole days left, counted on calendar days so "due tomorrow" never reads "0 days left".
    days_left = (timezone.localdate(due_at) - timezone.localdate(now)).days
    if days_left > 1:
        label = f"{days_left} days left"
    elif days_left == 1:
        label = "1 day left"
    elif days_left == 0:
        label = "Due today"
    else:
        overdue = -days_left
        label = f"{overdue} day{'s' if overdue > 1 else ''} overdue"
        level = "red"
    return Deadline(days_left=days_left, level=level, label=label, css=DEADLINE_CSS[level])


def mask_email(email: str) -> str:
    """`julien.moreau@example.com` -> `j***@example.com`: lists never show an address in full.

    A value that is not an address (the hash left after closure) is shortened instead.
    """
    local, at, domain = (email or "").strip().partition("@")
    if not at or not local or not domain:
        return f"{email[:8]}…" if len(email) > 8 else email
    return f"{local[0]}***@{domain}"


@dataclass(frozen=True)
class Findings:
    """What the lookup found: "5 records in 2 tools"."""

    records: int
    systems: list[str]

    def __str__(self) -> str:
        return self.label

    @property
    def label(self) -> str:
        if not self.records:
            return "Nothing found"
        records = f"{self.records} record{'s' if self.records > 1 else ''}"
        tools = len(self.systems)
        return f"{records} in {tools} tool{'s' if tools > 1 else ''}"


def findings(occurrences: list[dict] | None) -> Findings:
    """Totals of the connector results stored on a request."""
    records = 0
    systems: list[str] = []
    for result in occurrences or []:
        found = result.get("found") or 0
        records += found
        if found and result.get("system") not in systems:
            systems.append(result.get("system"))
    return Findings(records=records, systems=systems)


OBJECT_LABELS = {
    "customers": "Customer profile",
    "orders": "Orders",
    "newsletter_subscriptions": "Newsletter subscriptions",
    "contacts": "Contact",
    "contact": "Contact",
}
SYSTEM_LABELS = {"supabase": "Supabase", "airtable": "Airtable", "hubspot": "HubSpot"}


def object_label(obj: str) -> str:
    return OBJECT_LABELS.get(obj, obj.replace("_", " ").capitalize())


def system_label(system: str) -> str:
    return SYSTEM_LABELS.get(system, system.capitalize())


ACTOR_LABELS = {"agent": "Assistant", "dpo": "DPO", "system": "NEMI"}

# One sentence per status reached, as the DPO reads the timeline.
EVENT_TEXT = {
    Status.RECEIVED: "Request received",
    Status.CLASSIFIED: "Read and classified by the assistant",
    Status.NOT_APPLICABLE: "Not a request about personal data: closed",
    Status.NEEDS_REVIEW: "Sent to you for review",
    Status.NEEDS_INFO: "More information asked from the person",
    Status.PENDING_VALIDATION: "Person found: waiting for your approval",
    Status.APPROVED: "Deletion approved",
    Status.REJECTED: "Request rejected",
    Status.DELETED: "Deleted in every tool, nothing left",
    Status.ERROR: "A tool still holds data: deletion stopped",
    Status.PROOF_STORED: "Proof and certificate stored",
    Status.CLOSED: "Answer sent, request closed and anonymized",
}


def event_text(to_status: str) -> str:
    return EVENT_TEXT.get(to_status, to_status.replace("_", " ").capitalize())
