from django.db.models import Count, Q
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminRole
from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.audit.services import get_client_ip
from apps.psp.models import PSPZoneAssignment

from .models import PickupRequest
from .serializers import PickupRequestCreateSerializer, PickupRequestSerializer
from .services import create_pickup_request, transition_pickup_status


class PickupRequestViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Role-scoped endpoint for creating, viewing, and cancelling waste pickup requests."""

    queryset = PickupRequest.objects.select_related(
        "resident__user", "estate", "zone__lga", "psp"
    ).all()
    serializer_class = PickupRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "waste_type", "zone", "estate", "preferred_date"]
    search_fields = ["estate__name", "zone__name", "resident__unit_label", "resident__user__email"]

    def get_serializer_class(self):
        if self.action == "create":
            return PickupRequestCreateSerializer
        return PickupRequestSerializer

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
        if user.role == "driver" and hasattr(user, "psp_staff_profile"):
            return qs.filter(dispatch_stop__dispatch_run__driver=user.psp_staff_profile)
        return qs.none()

    def create(self, request, *args, **kwargs):
        user = request.user
        if user.role != "resident" or not hasattr(user, "resident_profile"):
            raise PermissionDenied("Only registered residents can submit pickup requests.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pickup = create_pickup_request(
            resident_profile=user.resident_profile,
            validated_data=serializer.validated_data,
            actor=user,
            ip_address=get_client_ip(request),
        )
        return Response(PickupRequestSerializer(pickup).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        pickup = self.get_object()
        user = request.user
        is_owner = (
            user.role == "resident"
            and hasattr(user, "resident_profile")
            and pickup.resident_id == user.resident_profile.id
        )
        if not (is_owner or user.role in ("admin", "psp_manager") or user.is_superuser):
            raise PermissionDenied("You do not have permission to cancel this pickup.")
        reason = request.data.get("reason", "")
        updated = transition_pickup_status(
            pickup=pickup,
            new_status=PickupRequest.Status.CANCELLED,
            actor=user,
            ip_address=get_client_ip(request),
            reason=reason,
        )
        return Response(PickupRequestSerializer(updated).data)

    @action(detail=True, methods=["get"])
    def timeline(self, request, pk=None):
        """Return chronological status/audit events for a pickup request."""
        pickup = self.get_object()
        logs = (
            AuditLog.objects.filter(entity_type="PickupRequest", entity_id=str(pickup.id))
            .select_related("actor")
            .order_by("created_at")
        )
        return Response(AuditLogSerializer(logs, many=True).data)

    @action(detail=False, methods=["get"], permission_classes=[IsAdminRole])
    def summary(self, request):
        """Aggregate operational metrics for admin monitoring."""
        counts = dict(
            PickupRequest.objects.values("status")
            .annotate(total=Count("id"))
            .values_list("status", "total")
        )
        total = sum(counts.values())
        return Response({"total_pickups": total, "by_status": counts})
