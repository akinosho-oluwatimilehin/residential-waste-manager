from rest_framework import serializers

from .models import Complaint


class ComplaintSerializer(serializers.ModelSerializer):
    resident_name = serializers.SerializerMethodField()
    estate_name = serializers.CharField(source="resident.estate.name", read_only=True)
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    psp_name = serializers.CharField(source="psp.name", read_only=True, default=None)
    resolved_by_email = serializers.EmailField(
        source="resolved_by.email", read_only=True, default=None
    )

    class Meta:
        model = Complaint
        fields = [
            "id",
            "resident",
            "resident_name",
            "estate_name",
            "pickup_request",
            "zone",
            "zone_name",
            "psp",
            "psp_name",
            "category",
            "subject",
            "description",
            "status",
            "resolution_notes",
            "resolved_by",
            "resolved_by_email",
            "resolved_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "resident",
            "zone",
            "psp",
            "status",
            "resolution_notes",
            "resolved_by",
            "resolved_at",
            "created_at",
            "updated_at",
        ]

    def get_resident_name(self, obj):
        return obj.resident.user.get_full_name() or obj.resident.user.email


class ComplaintCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = ["pickup_request", "category", "subject", "description"]


class ComplaintRespondSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            Complaint.Status.UNDER_REVIEW,
            Complaint.Status.RESOLVED,
            Complaint.Status.ESCALATED,
            Complaint.Status.CLOSED,
        ]
    )
    resolution_notes = serializers.CharField(required=False, allow_blank=True, default="")
