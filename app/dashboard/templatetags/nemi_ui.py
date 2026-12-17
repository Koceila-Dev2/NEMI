"""Template helpers shared by the DPO pages."""

from typing import Any

from django import template
from django.urls import NoReverseMatch, reverse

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
