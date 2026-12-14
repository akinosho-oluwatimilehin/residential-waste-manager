from django.db import transaction
from rest_framework import serializers

from apps.psp.models import PSPZoneAssignment
from apps.zones.models import Estate

from .models import ResidentProfile, User


class UserSummarySerializer(serializers.ModelSerializer):
    estate_id = serializers.IntegerField(source="resident_profile.estate_id", read_only=True, default=None)
    estate_name = serializers.CharField(source="resident_profile.estate.name", read_only=True, default=None)
    zone_id = serializers.IntegerField(source="resident_profile.estate.zone_id", read_only=True, default=None)
    zone_name = serializers.CharField(source="resident_profile.estate.zone.name", read_only=True, default=None)
    zone_psp_id = serializers.SerializerMethodField()
    zone_psp_name = serializers.SerializerMethodField()
    unit_label = serializers.CharField(source="resident_profile.unit_label", read_only=True, default=None)
    lat = serializers.DecimalField(
        source="resident_profile.lat", max_digits=9, decimal_places=6, read_only=True, default=None
    )
    lng = serializers.DecimalField(
        source="resident_profile.lng", max_digits=9, decimal_places=6, read_only=True, default=None
    )
    psp_id = serializers.IntegerField(source="psp_staff_profile.psp_id", read_only=True, default=None)
    psp_name = serializers.CharField(source="psp_staff_profile.psp.name", read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "role",
            "is_active",
            "estate_id",
            "estate_name",
            "zone_id",
            "zone_name",
            "zone_psp_id",
            "zone_psp_name",
            "unit_label",
            "lat",
            "lng",
            "psp_id",
            "psp_name",
        ]

    def _get_resident_psp(self, obj):
        profile = getattr(obj, "resident_profile", None)
        if not profile:
            return None
        assignment = (
            PSPZoneAssignment.objects.filter(
                zone_id=profile.estate.zone_id, is_active=True, psp__is_active=True
            )
            .select_related("psp")
            .order_by("-effective_from")
            .first()
        )
        return assignment.psp if assignment else None

    def get_zone_psp_id(self, obj):
        psp = self._get_resident_psp(obj)
        return psp.id if psp else None

    def get_zone_psp_name(self, obj):
        psp = self._get_resident_psp(obj)
        return psp.name if psp else None


class ResidentRegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    estate_id = serializers.PrimaryKeyRelatedField(
        queryset=Estate.objects.all(), source="estate"
    )
    unit_label = serializers.CharField(max_length=120)
    lat = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    lng = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    @transaction.atomic
    def create(self, validated_data):
        estate = validated_data.pop("estate")
        unit_label = validated_data.pop("unit_label")
        lat = validated_data.pop("lat", None)
        lng = validated_data.pop("lng", None)
        password = validated_data.pop("password")

        user = User.objects.create_user(
            role=User.Role.RESIDENT,
            password=password,
            **validated_data,
        )
        ResidentProfile.objects.create(
            user=user,
            estate=estate,
            unit_label=unit_label,
            lat=lat,
            lng=lng,
        )
        return user


class ProfileUpdateSerializer(serializers.Serializer):
    """Allow authenticated users (especially residents) to update contact and address info."""

    first_name = serializers.CharField(max_length=150, required=False)
    last_name = serializers.CharField(max_length=150, required=False)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    estate_id = serializers.PrimaryKeyRelatedField(
        queryset=Estate.objects.all(), source="estate", required=False
    )
    unit_label = serializers.CharField(max_length=120, required=False)
    lat = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    lng = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)

    def validate_email(self, value):
        user = self.context["request"].user
        normalized = value.lower()
        if User.objects.filter(email__iexact=normalized).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("Another user with this email already exists.")
        return normalized

    @transaction.atomic
    def update(self, instance, validated_data):
        for field in ("first_name", "last_name", "phone"):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        if "email" in validated_data:
            instance.email = validated_data["email"]
            instance.username = validated_data["email"]
        instance.save()

        profile = getattr(instance, "resident_profile", None)
        if profile:
            for field in ("estate", "unit_label", "lat", "lng"):
                if field in validated_data:
                    setattr(profile, field, validated_data[field])
            profile.save()

        return instance
