from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrPSPManager, IsDriverRole
from apps.audit.services import get_client_ip

from .models import DispatchRun, DispatchStop
from .serializers import (
    DispatchRunCreateSerializer,
    DispatchRunSerializer,
    DispatchStopSerializer,
    DispatchStopStatusSerializer,
    DriverLocationUpdateSerializer,
)
from .services import (
    create_dispatch_run,
    start_dispatch_run,
    update_driver_location,
    update_stop_status,
)


class DispatchRunViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Manage PSP dispatch runs and serve active routes to drivers."""

    queryset = (
        DispatchRun.objects.select_related("psp", "zone__lga", "driver__user")
        .prefetch_related("stops__pickup_request__estate", "stops__pickup_request__resident__user")
        .all()
    )
    serializer_class = DispatchRunSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "zone", "run_date", "driver"]

    def get_serializer_class(self):
        if self.action == "create":
            return DispatchRunCreateSerializer
        return DispatchRunSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == "admin":
            return qs
        if user.role == "psp_manager" and hasattr(user, "psp_staff_profile"):
            return qs.filter(psp=user.psp_staff_profile.psp)
        if user.role == "driver" and hasattr(user, "psp_staff_profile"):
            return qs.filter(driver=user.psp_staff_profile)
        return qs.none()

    def create(self, request, *args, **kwargs):
        user = request.user
        if user.role not in ("psp_manager", "admin") and not user.is_superuser:
            raise PermissionDenied("Only PSP managers or admins can create dispatch runs.")

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        driver = serializer.validated_data["driver"]
        psp = (
            user.psp_staff_profile.psp
            if user.role == "psp_manager" and hasattr(user, "psp_staff_profile")
            else driver.psp
        )

        run = create_dispatch_run(
            psp=psp,
            driver=driver,
            zone=serializer.validated_data["zone"],
            run_date=serializer.validated_data["run_date"],
            pickup_ids=serializer.validated_data["pickup_ids"],
            actor=user,
            ip_address=get_client_ip(request),
        )
        return Response(DispatchRunSerializer(run).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        run = self.get_object()
        user = request.user
        is_assigned_driver = (
            user.role == "driver"
            and hasattr(user, "psp_staff_profile")
            and run.driver_id == user.psp_staff_profile.id
        )
        if not (is_assigned_driver or user.role in ("psp_manager", "admin") or user.is_superuser):
            raise PermissionDenied("You are not authorized to start this run.")
        updated = start_dispatch_run(
            run=run, actor=user, ip_address=get_client_ip(request)
        )
        return Response(DispatchRunSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def update_location(self, request, pk=None):
        run = self.get_object()
        user = request.user
        is_assigned_driver = (
            user.role == "driver"
            and hasattr(user, "psp_staff_profile")
            and run.driver_id == user.psp_staff_profile.id
        )
        if not (is_assigned_driver or user.role in ("psp_manager", "admin") or user.is_superuser):
            raise PermissionDenied("You are not authorized to update location for this run.")

        serializer = DriverLocationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_driver_location(
            run=run,
            lat=serializer.validated_data["lat"],
            lng=serializer.validated_data["lng"],
            source=serializer.validated_data["source"],
            actor=user,
            ip_address=get_client_ip(request),
        )
        return Response(DispatchRunSerializer(updated).data)


class DispatchStopViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Driver endpoint to update stop arrival, collection, or skip outcomes."""

    queryset = DispatchStop.objects.select_related(
        "dispatch_run__driver", "pickup_request"
    ).all()
    serializer_class = DispatchStopSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=["post"])
    def update_status(self, request, pk=None):
        stop = self.get_object()
        user = request.user
        is_assigned_driver = (
            user.role == "driver"
            and hasattr(user, "psp_staff_profile")
            and stop.dispatch_run.driver_id == user.psp_staff_profile.id
        )
        if not (is_assigned_driver or user.role in ("psp_manager", "admin") or user.is_superuser):
            raise PermissionDenied("Only the assigned driver or PSP manager can update this stop.")

        serializer = DispatchStopStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = update_stop_status(
            stop=stop,
            new_status=serializer.validated_data["status"],
            driver_notes=serializer.validated_data["driver_notes"],
            actor=user,
            ip_address=get_client_ip(request),
        )
        return Response(DispatchStopSerializer(updated).data)


__all__ = ["DispatchRunViewSet", "DispatchStopViewSet", "IsAdminOrPSPManager", "IsDriverRole"]
