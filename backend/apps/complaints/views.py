from django.db.models import Q
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.audit.services import get_client_ip
from apps.psp.models import PSPZoneAssignment

from .models import Complaint
from .serializers import (
    ComplaintCreateSerializer,
    ComplaintRespondSerializer,
    ComplaintSerializer,
)
from .services import create_complaint, respond_to_complaint


class ComplaintViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Role-scoped endpoint for submitting, tracking, and resolving complaints."""

    queryset = Complaint.objects.select_related(
        "resident__user", "resident__estate", "zone", "psp", "resolved_by"
    ).all()
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "category", "zone", "psp"]
    search_fields = ["subject", "description", "resident__user__email", "zone__name"]

    def get_serializer_class(self):
        if self.action == "create":
            return ComplaintCreateSerializer
        return ComplaintSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == "admin":
            return qs
        if user.role == "resident" and hasattr(user, "resident_profile"):
            return qs.filter(resident=user.resident_profile)
        if user.role == "psp_manager" and hasattr(user, "psp_staff_profile"):
            psp = user.psp_staff_profile.psp
            active_zone_ids = PSPZoneAssignment.objects.filter(
                psp=psp, is_active=True
            ).values_list("zone_id", flat=True)
            return qs.filter(Q(psp=psp) | Q(psp__isnull=True, zone_id__in=active_zone_ids))
        return qs.none()

    def create(self, request, *args, **kwargs):
        user = request.user
        if user.role != "resident" or not hasattr(user, "resident_profile"):
            raise PermissionDenied("Only residents can submit complaints.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        complaint = create_complaint(
            resident_profile=user.resident_profile,
            validated_data=serializer.validated_data,
            actor=user,
            ip_address=get_client_ip(request),
        )
        return Response(ComplaintSerializer(complaint).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def respond(self, request, pk=None):
        complaint = self.get_object()
        user = request.user
        if user.role not in ("psp_manager", "admin") and not user.is_superuser:
            raise PermissionDenied("Only PSP managers or admins can respond to complaints.")

        serializer = ComplaintRespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        if new_status == Complaint.Status.CLOSED and user.role != "admin" and not user.is_superuser:
            raise PermissionDenied("Only admins can mark a complaint as closed.")

        updated = respond_to_complaint(
            complaint=complaint,
            new_status=new_status,
            resolution_notes=serializer.validated_data["resolution_notes"],
            actor=user,
            ip_address=get_client_ip(request),
        )
        return Response(ComplaintSerializer(updated).data)
