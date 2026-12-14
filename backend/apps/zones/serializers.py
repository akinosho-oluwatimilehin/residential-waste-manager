from rest_framework import serializers

from apps.psp.models import PSPZoneAssignment

from .models import Estate, LGA, Zone


def _active_psp_for_zone(zone_id):
    assignment = (
        PSPZoneAssignment.objects.filter(
            zone_id=zone_id, is_active=True, psp__is_active=True
        )
        .select_related("psp")
        .order_by("-effective_from")
        .first()
    )
    return assignment.psp if assignment else None


class LGASerializer(serializers.ModelSerializer):
    class Meta:
        model = LGA
        fields = ["id", "name", "code"]


class ZoneSerializer(serializers.ModelSerializer):
    lga_name = serializers.CharField(source="lga.name", read_only=True)
    active_psp_id = serializers.SerializerMethodField()
    active_psp_name = serializers.SerializerMethodField()

    class Meta:
        model = Zone
        fields = [
            "id",
            "lga",
            "lga_name",
            "name",
            "code",
            "boundary_geojson",
            "active_psp_id",
            "active_psp_name",
        ]

    def get_active_psp_id(self, obj):
        psp = _active_psp_for_zone(obj.id)
        return psp.id if psp else None

    def get_active_psp_name(self, obj):
        psp = _active_psp_for_zone(obj.id)
        return psp.name if psp else None


class EstateSerializer(serializers.ModelSerializer):
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    lga_name = serializers.CharField(source="zone.lga.name", read_only=True)
    active_psp_id = serializers.SerializerMethodField()
    active_psp_name = serializers.SerializerMethodField()

    class Meta:
        model = Estate
        fields = [
            "id",
            "zone",
            "zone_name",
            "lga_name",
            "name",
            "address",
            "center_lat",
            "center_lng",
            "is_gated",
            "access_notes",
            "active_psp_id",
            "active_psp_name",
        ]

    def get_active_psp_id(self, obj):
        psp = _active_psp_for_zone(obj.zone_id)
        return psp.id if psp else None

    def get_active_psp_name(self, obj):
        psp = _active_psp_for_zone(obj.zone_id)
        return psp.name if psp else None
