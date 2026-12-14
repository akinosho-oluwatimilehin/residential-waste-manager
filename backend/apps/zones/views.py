from rest_framework import permissions, viewsets

from apps.accounts.permissions import IsAdminRole
from apps.audit.services import get_client_ip, record_audit

from .models import Estate, LGA, Zone
from .serializers import EstateSerializer, LGASerializer, ZoneSerializer


class AdminWriteReadPublicMixin:
    """Allow public/authenticated reads (for registration & maps), restrict writes to admins."""

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [permissions.AllowAny()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        obj = serializer.save()
        model_name = obj.__class__.__name__
        record_audit(
            actor=self.request.user,
            action=f"zones.{model_name.lower()}_created",
            entity_type=model_name,
            entity_id=obj.id,
            changes={"name": getattr(obj, "name", str(obj))},
            ip_address=get_client_ip(self.request),
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        model_name = obj.__class__.__name__
        record_audit(
            actor=self.request.user,
            action=f"zones.{model_name.lower()}_updated",
            entity_type=model_name,
            entity_id=obj.id,
            changes={"name": getattr(obj, "name", str(obj))},
            ip_address=get_client_ip(self.request),
        )


class LGAViewSet(AdminWriteReadPublicMixin, viewsets.ModelViewSet):
    queryset = LGA.objects.all()
    serializer_class = LGASerializer
    search_fields = ["name", "code"]


class ZoneViewSet(AdminWriteReadPublicMixin, viewsets.ModelViewSet):
    queryset = Zone.objects.select_related("lga").all()
    serializer_class = ZoneSerializer
    filterset_fields = ["lga"]
    search_fields = ["name", "code", "lga__name"]


class EstateViewSet(AdminWriteReadPublicMixin, viewsets.ModelViewSet):
    queryset = Estate.objects.select_related("zone__lga").all()
    serializer_class = EstateSerializer
    filterset_fields = ["zone", "zone__lga", "is_gated"]
    search_fields = ["name", "address", "zone__name"]
