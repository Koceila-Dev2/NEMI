"""Internal API called by n8n. Contract: docs/contract.md, section 4.3."""

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api import serializers
from api.authentication import IsServiceClient, ServiceTokenAuthentication
from api.idempotency import idempotent
from connectors import supabase
from dsr import services
from dsr.models import DeletionRequest, Status
from organizations.models import Organization
from proofs import services as proof_services

STUB_HEADER = "X-NEMI-Stub"


class InternalAPIView(APIView):
    authentication_classes = [ServiceTokenAuthentication]
    permission_classes = [IsServiceClient]


def _stub(data: dict, code: int = status.HTTP_200_OK) -> Response:
    response = Response(data, status=code)
    response[STUB_HEADER] = "true"
    return response


def _valid(serializer_class: type, request: Request) -> dict:
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


# --- Real endpoints ---------------------------------------------------------------------


class RequestCreateView(InternalAPIView):
    @idempotent("requests.create")
    def post(self, request: Request) -> Response:
        data = _valid(serializers.RequestCreateSerializer, request)
        organization = get_object_or_404(Organization, slug=data.pop("organization_slug"))
        deletion_request, created = services.register_request(organization=organization, **data)
        return Response(
            {"request_id": deletion_request.pk, "status": deletion_request.status},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MailView(InternalAPIView):
    def post(self, request: Request, request_id: int) -> Response:
        data = _valid(serializers.MailSerializer, request)
        deletion_request = get_object_or_404(DeletionRequest, pk=request_id)
        if services.claim_mail(deletion_request, data["mail_type"]):
            return Response({"send": True}, status=status.HTTP_201_CREATED)
        return Response({"send": False}, status=status.HTTP_200_OK)


class ByThreadView(InternalAPIView):
    def get(self, request: Request, thread_id: str) -> Response:
        deletion_request = (
            DeletionRequest.objects.filter(thread_id=thread_id).order_by("-received_at").first()
        )
        if deletion_request is None:
            return Response({"detail": "No request for this thread."}, status=404)
        return Response({"request_id": deletion_request.pk, "status": deletion_request.status})


class DueSoonView(InternalAPIView):
    def get(self, request: Request) -> Response:
        try:
            days = int(request.query_params.get("days", services.ORANGE_ALERT_DAY))
        except ValueError:
            days = -1
        if not 0 <= days <= 365:
            return Response({"detail": "days must be an integer between 0 and 365."}, status=400)
        return Response(
            [
                {
                    "request_id": item.request.pk,
                    "organization_slug": item.request.organization.slug,
                    "days_left": item.days_left,
                    "level": item.level,
                }
                for item in services.requests_due_soon(min_age_days=days)
            ]
        )


# --- Request lifecycle, connectors and proofs. ---


class ClassificationView(InternalAPIView):
    @idempotent("requests.classification", required=False)
    def post(self, request: Request, request_id: int) -> Response:
        get_object_or_404(DeletionRequest, pk=request_id)
        data = _valid(serializers.ClassificationSerializer, request)
        result = services.record_classification(request_id, **data)
        return Response({"status": result.status})


class OccurrencesView(InternalAPIView):
    @idempotent("requests.occurrences", required=False)
    def post(self, request: Request, request_id: int) -> Response:
        get_object_or_404(DeletionRequest, pk=request_id)
        data = _valid(serializers.ResultsSerializer, request)
        result = services.record_occurrences(request_id, [dict(r) for r in data["results"]])
        return Response({"status": result.status})


class TransitionView(InternalAPIView):
    def post(self, request: Request, request_id: int) -> Response:
        get_object_or_404(DeletionRequest, pk=request_id)
        data = _valid(serializers.TransitionSerializer, request)
        result = services.api_transition(
            request_id,
            data["to_status"],
            data["actor"],
            data["note"],
            allow_dpo_decisions=settings.INTERNAL_API_ALLOW_DPO_TRANSITIONS,
        )
        return Response({"status": result.status})


def _lookup(request: Request) -> tuple[DeletionRequest, dict]:
    data = _valid(serializers.ConnectorLookupSerializer, request)
    return get_object_or_404(DeletionRequest, pk=data["request_id"]), data


class SupabaseFindView(InternalAPIView):
    def post(self, request: Request) -> Response:
        _, data = _lookup(request)
        return Response({"results": supabase.find(data["email"])})


class SupabaseDeleteView(InternalAPIView):
    def post(self, request: Request) -> Response:
        deletion_request, data = _lookup(request)
        if deletion_request.status != Status.APPROVED:
            raise services.TransitionNotAllowed(
                deletion_request.pk, deletion_request.status, Status.DELETED
            )
        if data["email"].strip().lower() != deletion_request.sender_email.strip().lower():
            return Response(
                {
                    "detail": "The email is not the one of the request: nothing was deleted.",
                    "status": deletion_request.status,
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"results": supabase.delete(data["email"])})


class ProofsView(InternalAPIView):
    @idempotent("requests.proofs", required=False)
    def post(self, request: Request, request_id: int) -> Response:
        get_object_or_404(DeletionRequest, pk=request_id)
        data = _valid(serializers.ProofsSerializer, request)
        outcome = proof_services.record_proofs(
            request_id, data["attempt"], [dict(r) for r in data["results"]]
        )
        path = proof_services.certificate_path(outcome.request)
        return Response(
            {
                "status": outcome.request.status,
                "certificate_url": request.build_absolute_uri(path) if outcome.stored else None,
                "certificate_sha256": outcome.request.certificate_sha256 or None,
            }
        )


# --- Stub: contract-shaped answer, no state change. Replaced by T10. ---


class CloseStubView(InternalAPIView):
    def post(self, request: Request, request_id: int) -> Response:
        get_object_or_404(DeletionRequest, pk=request_id)
        return _stub({"status": Status.CLOSED})
