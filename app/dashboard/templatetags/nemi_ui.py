"""Template helpers shared by the DPO pages."""

from typing import Any

from django import template
from django.urls import NoReverseMatch, reverse
from django.utils.dateparse import parse_datetime
from django.utils.html import format_html

from dashboard import display

register = template.Library()


@register.inclusion_tag("components/nav_link.html", takes_context=True)
def nav_link(
    context: template.Context, url_name: str, label: str, icon: str, also: str = ""
) -> dict[str, Any]:
    """A sidebar link, marked as the current page when its URL matches.

    `also` lists other URL names, comma separated, that keep the link active (the detail of a
    request keeps "Dashboard" active). A page that does not exist yet is shown disabled.
    """
    try:
        href = reverse(url_name)
    except NoReverseMatch:
        href = None
    match = getattr(context.get("request"), "resolver_match", None)
    current = match.view_name if match else ""
    names = {url_name, *(name.strip() for name in also.split(",") if name.strip())}
    active = href is not None and current in names
    return {"href": href, "label": label, "icon": icon, "active": active}


@register.inclusion_tag("components/status_badge.html")
def status_badge(status: str, outcome: str = "") -> dict[str, Any]:
    """Status pill of a request: `{% status_badge request.status %}`."""
    return {"badge": display.status_badge(status, outcome)}


@register.inclusion_tag("components/deadline.html")
def deadline(request: Any) -> dict[str, Any]:
    """Colored countdown of an open request ("12 days left"); a dash once it is final."""
    return {"deadline": display.deadline(request.received_at, request.due_at, request.status)}


@register.filter
def mask_email(email: str) -> str:
    """`{{ request.sender_email|mask_email }}` -> `j***@example.com`."""
    return display.mask_email(email)


@register.filter
def findings(occurrences: list[dict] | None) -> display.Findings:
    """`{{ request.occurrences|findings }}` -> "5 records in 2 tools"."""
    return display.findings(occurrences)


@register.simple_tag
def request_badge(request: Any) -> str:
    """Status pill of a request; a closed one shows its outcome (Deleted, Rejected)."""
    entry = getattr(request, "registry_entry", None) if request.status == "closed" else None
    badge = display.status_badge(request.status, entry.outcome if entry else "")
    return format_html('<span class="badge {}">{}</span>', badge.css, badge.label)


@register.filter
def object_label(obj: str) -> str:
    """`customers` -> "Customer profile"."""
    return display.object_label(obj)


@register.filter
def system_label(system: str) -> str:
    """`supabase` -> "Supabase"."""
    return display.system_label(system)


@register.filter
def event_text(to_status: str) -> str:
    """Sentence of the timeline for the status an event reached."""
    return display.event_text(to_status)


@register.filter
def actor_label(actor: str) -> str:
    """`agent` -> "Assistant"."""
    return display.ACTOR_LABELS.get(actor, actor)


@register.filter
def parse_iso(value: str | None) -> Any:
    """ISO 8601 text (as stored in a certificate) -> datetime, for the `date` filter."""
    return parse_datetime(value) if value else None
