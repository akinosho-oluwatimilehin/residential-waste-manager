from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import User

from .models import PSPCompany, PSPStaffProfile, PSPZoneAssignment


class PSPCompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = PSPCompany
        fields = [
            "id",
            "name",
            "lawma_license_no",
            "contact_phone",
            "contact_email",
            "depot_lat",
            "depot_lng",
            "is_active",
            "created_at",
        ]


class PSPZoneAssignmentSerializer(serializers.ModelSerializer):
    psp_name = serializers.CharField(source="psp.name", read_only=True)
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    lga_name = serializers.CharField(source="zone.lga.name", read_only=True)

    class Meta:
        model = PSPZoneAssignment
        fields = [
            "id",
            "psp",
            "psp_name",
            "zone",
            "zone_name",
            "lga_name",
            "effective_from",
            "effective_to",
            "is_active",
        ]

    def validate(self, attrs):
        instance = PSPZoneAssignment(
            pk=self.instance.pk if self.instance else None,
            psp=attrs.get("psp", self.instance.psp if self.instance else None),
            zone=attrs.get("zone", self.instance.zone if self.instance else None),
            effective_from=attrs.get(
                "effective_from", self.instance.effective_from if self.instance else None
            ),
            effective_to=attrs.get(
                "effective_to", self.instance.effective_to if self.instance else None
            ),
            is_active=attrs.get(
                "is_active", self.instance.is_active if self.instance else True
            ),
        )
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return attrs


class PSPStaffSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    psp_name = serializers.CharField(source="psp.name", read_only=True)

    class Meta:
        model = PSPStaffProfile
        fields = [
            "id",
            "user",
            "email",
            "first_name",
            "last_name",
            "phone",
            "psp",
            "psp_name",
            "staff_role",
            "vehicle_plate",
            "driver_license_no",
            "is_available",
        ]


class CreatePSPDriverSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    psp = serializers.PrimaryKeyRelatedField(
        queryset=PSPCompany.objects.all(), required=False
    )
    vehicle_plate = serializers.CharField(max_length=25)
    driver_license_no = serializers.CharField(max_length=50, required=False, allow_blank=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    @transaction.atomic
    def create(self, validated_data):
        psp = validated_data.pop("psp")
        vehicle_plate = validated_data.pop("vehicle_plate")
        driver_license_no = validated_data.pop("driver_license_no", "")
        password = validated_data.pop("password")

        user = User.objects.create_user(
            role=User.Role.DRIVER,
            password=password,
            **validated_data,
        )
        return PSPStaffProfile.objects.create(
            user=user,
            psp=psp,
            staff_role=PSPStaffProfile.StaffRole.DRIVER,
            vehicle_plate=vehicle_plate,
            driver_license_no=driver_license_no,
        )
