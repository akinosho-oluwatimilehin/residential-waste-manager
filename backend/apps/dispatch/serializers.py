from rest_framework import serializers

from apps.psp.models import PSPStaffProfile
from apps.zones.models import Zone

from .models import DispatchRun, DispatchStop


class DispatchStopSerializer(serializers.ModelSerializer):
    estate_name = serializers.CharField(source="pickup_request.estate.name", read_only=True)
    unit_label = serializers.CharField(source="pickup_request.resident.unit_label", read_only=True)
    resident_name = serializers.SerializerMethodField()
    waste_type = serializers.CharField(source="pickup_request.waste_type", read_only=True)
    bag_count_est = serializers.IntegerField(source="pickup_request.bag_count_est", read_only=True)
    pickup_lat = serializers.DecimalField(
        source="pickup_request.pickup_lat", max_digits=9, decimal_places=6, read_only=True
    )
    pickup_lng = serializers.DecimalField(
        source="pickup_request.pickup_lng", max_digits=9, decimal_places=6, read_only=True
    )
    notes = serializers.CharField(source="pickup_request.notes", read_only=True)

    class Meta:
        model = DispatchStop
        fields = [
            "id",
            "dispatch_run",
            "pickup_request",
            "stop_sequence",
            "status",
            "driver_notes",
            "arrived_at",
            "completed_at",
            "estate_name",
            "unit_label",
            "resident_name",
            "waste_type",
            "bag_count_est",
            "pickup_lat",
            "pickup_lng",
            "notes",
        ]

    def get_resident_name(self, obj):
        user = obj.pickup_request.resident.user
        return user.get_full_name() or user.email


class DispatchRunSerializer(serializers.ModelSerializer):
    psp_name = serializers.CharField(source="psp.name", read_only=True)
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    driver_name = serializers.SerializerMethodField()
    vehicle_plate = serializers.CharField(source="driver.vehicle_plate", read_only=True)
    stops = DispatchStopSerializer(many=True, read_only=True)

    class Meta:
        model = DispatchRun
        fields = [
            "id",
            "psp",
            "psp_name",
            "driver",
            "driver_name",
            "vehicle_plate",
            "zone",
            "zone_name",
            "run_date",
            "status",
            "route_geojson",
            "route_steps",
            "total_distance_m",
            "estimated_duration_s",
            "current_lat",
            "current_lng",
            "location_source",
            "location_updated_at",
            "started_at",
            "completed_at",
            "created_at",
            "stops",
        ]

    def get_driver_name(self, obj):
        user = obj.driver.user
        return user.get_full_name() or user.email


class DispatchRunCreateSerializer(serializers.Serializer):
    driver_id = serializers.PrimaryKeyRelatedField(
        queryset=PSPStaffProfile.objects.filter(staff_role=PSPStaffProfile.StaffRole.DRIVER),
        source="driver",
    )
    zone_id = serializers.PrimaryKeyRelatedField(queryset=Zone.objects.all(), source="zone")
    run_date = serializers.DateField()
    pickup_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), min_length=1
    )


class DispatchStopStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            DispatchStop.Status.EN_ROUTE,
            DispatchStop.Status.ARRIVED,
            DispatchStop.Status.COLLECTED,
            DispatchStop.Status.SKIPPED,
        ]
    )
    driver_notes = serializers.CharField(required=False, allow_blank=True, default="")


class DriverLocationUpdateSerializer(serializers.Serializer):
    lat = serializers.DecimalField(max_digits=9, decimal_places=6)
    lng = serializers.DecimalField(max_digits=9, decimal_places=6)
    source = serializers.ChoiceField(choices=["gps", "manual"], default="gps")
