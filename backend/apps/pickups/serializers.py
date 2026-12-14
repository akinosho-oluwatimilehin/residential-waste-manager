from rest_framework import serializers

from .models import PickupRequest


class PickupRequestSerializer(serializers.ModelSerializer):
    resident_name = serializers.SerializerMethodField()
    unit_label = serializers.CharField(source="resident.unit_label", read_only=True)
    estate_name = serializers.CharField(source="estate.name", read_only=True)
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    lga_name = serializers.CharField(source="zone.lga.name", read_only=True)
    psp_name = serializers.CharField(source="psp.name", read_only=True, default=None)

    class Meta:
        model = PickupRequest
        fields = [
            "id",
            "resident",
            "resident_name",
            "unit_label",
            "estate",
            "estate_name",
            "zone",
            "zone_name",
            "lga_name",
            "psp",
            "psp_name",
            "waste_type",
            "bag_count_est",
            "preferred_date",
            "time_window",
            "status",
            "pickup_lat",
            "pickup_lng",
            "notes",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "resident", "estate", "zone", "psp", "status", "created_at", "updated_at"]

    def get_resident_name(self, obj):
        return obj.resident.user.get_full_name() or obj.resident.user.email


class PickupRequestCreateSerializer(serializers.ModelSerializer):
    pickup_lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True
    )
    pickup_lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True
    )

    class Meta:
        model = PickupRequest
        fields = [
            "psp",
            "waste_type",
            "bag_count_est",
            "preferred_date",
            "time_window",
            "pickup_lat",
            "pickup_lng",
            "notes",
        ]
        extra_kwargs = {
            "psp": {"required": False, "allow_null": True},
        }
