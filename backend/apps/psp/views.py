from rest_framework import permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrPSPManager, IsAdminRole
from apps.audit.services import get_client_ip, record_audit

from .models import PSPCompany, PSPStaffProfile, PSPZoneAssignment
from .serializers import (
    CreatePSPDriverSerializer,
    PSPCompanySerializer,
    PSPStaffSerializer,
    PSPZoneAssignmentSerializer,
)


class PSPCompanyViewSet(viewsets.ModelViewSet):
    queryset = PSPCompany.objects.all()
    serializer_class = PSPCompanySerializer
    search_fields = ["name", "lawma_license_no"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        psp = serializer.save()
        record_audit(
            actor=self.request.user,
            action="psp.company_created",
            entity_type="PSPCompany",
            entity_id=psp.id,
            changes={"name": psp.name, "license": psp.lawma_license_no},
            ip_address=get_client_ip(self.request),
        )


class PSPZoneAssignmentViewSet(viewsets.ModelViewSet):
    queryset = PSPZoneAssignment.objects.select_related("psp", "zone__lga").all()
    serializer_class = PSPZoneAssignmentSerializer
    filterset_fields = ["psp", "zone", "is_active"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.IsAuthenticated()]
        return [IsAdminRole()]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == "psp_manager" and hasattr(user, "psp_staff_profile"):
            return qs.filter(psp=user.psp_staff_profile.psp)
        return qs

    def perform_create(self, serializer):
        assignment = serializer.save()
        record_audit(
            actor=self.request.user,
            action="psp.zone_assigned",
            entity_type="PSPZoneAssignment",
            entity_id=assignment.id,
            changes={"psp_id": assignment.psp_id, "zone_id": assignment.zone_id},
            ip_address=get_client_ip(self.request),
        )

    def perform_update(self, serializer):
        assignment = serializer.save()
        record_audit(
            actor=self.request.user,
            action="psp.zone_assignment_updated",
            entity_type="PSPZoneAssignment",
            entity_id=assignment.id,
            changes={
                "psp_id": assignment.psp_id,
                "zone_id": assignment.zone_id,
                "is_active": assignment.is_active,
            },
            ip_address=get_client_ip(self.request),
        )


class PSPStaffViewSet(viewsets.ModelViewSet):
    queryset = PSPStaffProfile.objects.select_related("user", "psp").all()
    serializer_class = PSPStaffSerializer
    permission_classes = [IsAdminOrPSPManager]
    filterset_fields = ["psp", "staff_role", "is_available"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == "psp_manager" and hasattr(user, "psp_staff_profile"):
            return qs.filter(psp=user.psp_staff_profile.psp)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = CreatePSPDriverSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if user.role == "psp_manager":
            if not hasattr(user, "psp_staff_profile"):
                raise PermissionDenied("PSP manager profile is missing.")
            psp = user.psp_staff_profile.psp
        else:
            psp = serializer.validated_data.get("psp")
            if psp is None:
                return Response(
                    {"psp": "This field is required for admins."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        staff = serializer.save(psp=psp)
        record_audit(
            actor=user,
            action="psp.driver_created",
            entity_type="PSPStaffProfile",
            entity_id=staff.id,
            changes={"email": staff.user.email, "psp_id": psp.id},
            ip_address=get_client_ip(request),
        )
        return Response(PSPStaffSerializer(staff).data, status=status.HTTP_201_CREATED)
