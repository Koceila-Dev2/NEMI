"""Views of the DPO pages. Queries go through `for_user`: never another organization's rows."""

import csv
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, TemplateView, View
from django.views.generic.detail import SingleObjectMixin

from connectors.models import Connector
from dashboard.board import board_for, found_rows, register_for
from dashboard.forms import ConnectorSettingsForm, SignInForm
from dsr import decisions
from dsr.models import DeletionRequest, Status
from dsr.routing import is_identity_result
from dsr.services import TransitionNotAllowed
from organizations.models import Membership
from organizations.scoping import OrganizationScopedMixin
from proofs.models import DeletionProof
from proofs.services import build_certificate, certificate_sha256

DECIDING_ROLES = (Membership.Role.ADMIN, Membership.Role.DPO)
# Statuses that move on their own: the detail page refreshes itself until they settle.
MOVING_STATUSES = (
    Status.RECEIVED,
    Status.CLASSIFIED,
    Status.APPROVED,
    Status.DELETED,
    Status.PROOF_STORED,
    Status.REJECTED,
)


def manages(user: Any, organization_id: int) -> bool:
    """A DPO or an admin of the organization: decides on its requests and sets its tools."""
    return Membership.objects.filter(
        user=user, organization_id=organization_id, role__in=DECIDING_ROLES
    ).exists()


def can_decide(user: Any, request: DeletionRequest) -> bool:
    """Only a DPO or an admin of the request's organization decides; a viewer only reads."""
    return manages(user, request.organization_id)


class SignInView(auth_views.LoginView):
    """Sign-in page. A signed-in user goes straight to the dashboard."""

    template_name = "dashboard/sign_in.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True
    next_page = reverse_lazy("dashboard:home")


class SignOutView(auth_views.LogoutView):
    """Sign-out (POST only), back to the sign-in page."""

    next_page = reverse_lazy("login")


class HtmxLoginRequiredMixin(LoginRequiredMixin):
    """A fragment requested by htmx after the session ended sends the whole page to sign-in,
    instead of swapping the sign-in page into a corner of the dashboard."""

    def handle_no_permission(self) -> HttpResponse:
        if self.request.headers.get("HX-Request") and not self.request.user.is_authenticated:
            login = redirect_to_login("/", settings.LOGIN_URL)
            return HttpResponse(headers={"HX-Redirect": login["Location"]})
        return super().handle_no_permission()


class HomeView(HtmxLoginRequiredMixin, TemplateView):
    """Dashboard: what waits for the DPO, the latest requests, the totals."""

    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {**super().get_context_data(**kwargs), "board": board_for(self.request.user)}


class BoardView(HomeView):
    """The dashboard's content alone, fetched by htmx every 3 seconds."""

    template_name = "dashboard/_board.html"


class RequestDetailView(HtmxLoginRequiredMixin, OrganizationScopedMixin, DetailView):
    """One request: summary, what was found, timeline. Another organization's is a 404."""

    model = DeletionRequest
    template_name = "dashboard/request_detail.html"
    context_object_name = "dsr"

    def get_queryset(self):
        # Extends the mixin's queryset, so the organization isolation stays in one place.
        return super().get_queryset().select_related("organization", "registry_entry")

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["events"] = self.object.events.order_by("created_at", "pk")
        rows = found_rows(self.object, self.request.user)
        context["found_rows"] = rows
        context["after_deletion"] = any(row.remaining is not None for row in rows)
        context["can_decide"] = can_decide(self.request.user, self.object)
        context["duplicate"] = any(
            (result.get("found") or 0) > 1
            for result in self.object.occurrences or []
            if is_identity_result(result)
        )
        context["moving"] = self.object.status in MOVING_STATUSES
        return context


class DecisionView(HtmxLoginRequiredMixin, OrganizationScopedMixin, SingleObjectMixin, View):
    """POST a DPO decision on a request: approve, reject, confirm, dismiss or retry.

    The decision services lock the request and ignore a second click, so n8n is called once.
    """

    model = DeletionRequest
    http_method_names = ["post"]

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        dsr = self.get_object()  # 404 for another organization
        if not can_decide(request.user, dsr):
            raise PermissionDenied("Only a DPO or an admin can decide.")
        action = request.POST.get("action", "")
        try:
            decision = self._decide(action, dsr, request)
        except decisions.ReasonRequired:
            messages.error(request, "Write the reason sent to the person, then reject again.")
        except TransitionNotAllowed:
            dsr.refresh_from_db()
            messages.info(
                request, f"Nothing done: this request is now {dsr.get_status_display().lower()}."
            )
        else:
            if decision is None:
                messages.error(request, "Unknown action.")
            elif decision.changed:
                messages.success(request, DONE[action])
            else:
                messages.info(request, "Already done: nothing was sent twice.")
        return HttpResponseRedirect(reverse("dashboard:request-detail", args=[dsr.pk]))

    def _decide(self, action: str, dsr: DeletionRequest, request: HttpRequest):
        user = request.user
        if action == "approve":
            return decisions.approve(dsr, user)
        if action == "reject":
            return decisions.reject(dsr, user, request.POST.get("reason", ""))
        if action == "confirm":
            return decisions.confirm(dsr, user)
        if action == "dismiss":
            return decisions.dismiss(dsr, user)
        if action == "retry":
            return decisions.retry(dsr, user)
        return None


DONE = {
    "approve": "Deletion approved. NEMI is deleting the data now.",
    "reject": "Request rejected. NEMI sends the refusal to the person.",
    "confirm": "Confirmed. The request now waits for your approval.",
    "dismiss": "Dismissed: not an erasure request.",
    "retry": "Retry sent. NEMI is deleting what is left.",
}


# What each tool does for NEMI, and the tools announced next.
TOOL_ROLES = {
    "gmail": "Receives the requests and sends the answers.",
    "supabase": "Customer profile, orders and newsletter: searched, then deleted together.",
    "airtable": "Contact list: searched, then deleted.",
    "hubspot": "CRM contacts: searched, then deleted with the GDPR delete.",
}
COMING_SOON = ("HubSpot", "Brevo", "Shopify", "Google Sheets", "Mailchimp", "Stripe")


# Tools NEMI searches and deletes in today. The others are shown as coming soon.
SUPPORTED_SYSTEMS = ("gmail", "supabase", "airtable")


def _settings_prefix(connector: Connector) -> str:
    return f"tool-{connector.pk}"


class ToolsView(HtmxLoginRequiredMixin, TemplateView):
    """Tools of the user's organizations (J9): a DPO or an admin turns each one on or off and
    picks its mode; a viewer only reads. The next tools are shown as coming soon."""

    template_name = "dashboard/tools.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        user = self.request.user
        connectors = list(
            Connector.objects.for_user(user)
            .filter(system__in=SUPPORTED_SYSTEMS)
            .select_related("organization")
            .order_by("organization__name", "system")
        )
        managed = set(
            Membership.objects.filter(user=user, role__in=DECIDING_ROLES).values_list(
                "organization_id", flat=True
            )
        )
        for connector in connectors:
            connector.role = TOOL_ROLES.get(connector.system, "")
            if connector.organization_id in managed:
                connector.form = ConnectorSettingsForm(
                    instance=connector, prefix=_settings_prefix(connector)
                )
        shown = {connector.get_system_display() for connector in connectors}
        return {
            **super().get_context_data(**kwargs),
            "connectors": connectors,
            "several_organizations": len({c.organization_id for c in connectors}) > 1,
            "coming_soon": [name for name in COMING_SOON if name not in shown],
        }


class ToolSettingsView(HtmxLoginRequiredMixin, View):
    """Save the settings of one tool (POST only), then go back to the tools page."""

    http_method_names = ["post"]

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        connector = get_object_or_404(
            Connector.objects.for_user(request.user).filter(system__in=SUPPORTED_SYSTEMS), pk=pk
        )
        if not manages(request.user, connector.organization_id):
            raise PermissionDenied("Only a DPO or an admin can change the tools.")
        form = ConnectorSettingsForm(
            request.POST, instance=connector, prefix=_settings_prefix(connector)
        )
        name = connector.get_system_display()
        if not form.is_valid():
            messages.error(request, f"{name}: these settings could not be saved.")
        elif not form.has_changed():
            messages.info(request, f"{name}: nothing changed.")
        else:
            form.save()
            state = "active" if connector.enabled else "paused"
            messages.success(
                request, f"{name} saved: {state}, {connector.get_mode_display().lower()} mode."
            )
        return HttpResponseRedirect(f"{reverse('dashboard:tools')}#tool-{connector.system}")


def _certified_request(token: str) -> DeletionRequest:
    """The request whose certificate this token opens. The token (256 random bits) is the key."""
    try:
        return DeletionRequest.objects.select_related("organization").get(
            certificate_token=token, certificate_sha256__gt=""
        )
    except DeletionRequest.DoesNotExist as error:
        raise Http404("No certificate for this link.") from error


class CertificateView(TemplateView):
    """Public erasure certificate (J13), opened from the link in the confirmation email.

    No login: the unguessable token is the key. The page holds no personal data, only counts,
    hashes and dates, and checks that the certificate still matches its recorded SHA-256.
    """

    template_name = "dashboard/certificate.html"

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = super().get(request, *args, **kwargs)
        response["X-Robots-Tag"] = "noindex, nofollow"
        response["Referrer-Policy"] = "no-referrer"
        return response

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        dsr = _certified_request(kwargs["token"])
        certificate = build_certificate(dsr)
        sha256 = certificate_sha256(certificate)
        entry = getattr(dsr, "registry_entry", None)
        proofs = DeletionProof.objects.for_organization(dsr.organization_id).filter(
            request=dsr, attempt=dsr.attempt
        )
        return {
            **super().get_context_data(**kwargs),
            "dsr": dsr,
            "certificate": certificate,
            "proofs": proofs.order_by("system", "object"),
            "sha256": dsr.certificate_sha256,
            "verified": sha256 == dsr.certificate_sha256,
            "closed_at": entry.closed_at if entry else None,
        }


def certificate_json(request: HttpRequest, token: str) -> JsonResponse:
    """The certificate as canonical JSON: its SHA-256 is the one printed on the page."""
    dsr = _certified_request(token)
    response = JsonResponse(
        build_certificate(dsr),
        json_dumps_params={"sort_keys": True, "separators": (",", ":"), "ensure_ascii": False},
    )
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Content-Disposition"] = f'inline; filename="nemi-certificate-{dsr.pk}.json"'
    return response


class RegisterView(HtmxLoginRequiredMixin, TemplateView):
    """Proofs and register (J14): every closed request, its outcome and its certificate."""

    template_name = "dashboard/register.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        return {**super().get_context_data(**kwargs), "register": register_for(self.request.user)}


REGISTER_CSV_COLUMNS = (
    "request_id",
    "organization",
    "request_type",
    "outcome",
    "received_at",
    "closed_at",
    "days_to_close",
    "systems",
    "email_sha256",
    "certificate_sha256",
    "certificate_url",
)


class RegisterExportView(RegisterView):
    """The register as CSV, for an audit (J15). Hashes only: no personal data in clear."""

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="nemi-register.csv"'
        writer = csv.writer(response)
        writer.writerow(REGISTER_CSV_COLUMNS)
        for entry in register_for(request.user).entries:
            token = entry.request.certificate_token if entry.request else None
            url = ""
            if token and entry.certificate_sha256:
                url = request.build_absolute_uri(reverse("dashboard:certificate", args=[token]))
            writer.writerow(
                [
                    entry.request_id or "",
                    entry.organization.slug,
                    entry.request_type,
                    entry.outcome,
                    entry.received_at.isoformat(),
                    entry.closed_at.isoformat(),
                    entry.days_to_close,
                    " ".join(entry.systems or []),
                    entry.email_sha256,
                    entry.certificate_sha256,
                    url,
                ]
            )
        return response
