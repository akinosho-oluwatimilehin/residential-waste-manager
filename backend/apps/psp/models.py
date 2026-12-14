from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class PSPCompany(models.Model):
    """Private Sector Participant (PSP) waste collection company licensed in Lagos."""

    name = models.CharField(max_length=150, unique=True)
    lawma_license_no = models.CharField(max_length=60, unique=True)
    contact_phone = models.CharField(max_length=20)
    contact_email = models.EmailField()
    depot_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    depot_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "PSP Company"
        verbose_name_plural = "PSP Companies"

    def __str__(self):
        return f"{self.name} ({self.lawma_license_no})"


class PSPZoneAssignment(models.Model):
    """Tracks historical and active zone assignments for PSP operators."""

    psp = models.ForeignKey(PSPCompany, on_delete=models.CASCADE, related_name="zone_assignments")
    zone = models.ForeignKey("zones.Zone", on_delete=models.PROTECT, related_name="psp_assignments")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-effective_from"]

    def clean(self):
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError("effective_to cannot be earlier than effective_from.")
        if self.is_active and self.zone_id:
            overlap_qs = PSPZoneAssignment.objects.filter(
                zone_id=self.zone_id, is_active=True
            ).exclude(pk=self.pk)
            if self.effective_to:
                overlap_qs = overlap_qs.filter(effective_from__lte=self.effective_to)
            overlap_qs = overlap_qs.filter(
                Q(effective_to__isnull=True) | Q(effective_to__gte=self.effective_from)
            )
            conflict = overlap_qs.select_related("psp").first()
            if conflict:
                raise ValidationError(
                    f"Zone is already actively assigned to {conflict.psp.name} "
                    f"(overlapping effective dates)."
                )

    def __str__(self):
        return f"{self.psp.name} -> {self.zone.name}"


class PSPStaffProfile(models.Model):
    """Links PSP managers and collection drivers to their PSP company."""

    class StaffRole(models.TextChoices):
        MANAGER = "manager", "PSP Manager"
        DRIVER = "driver", "Driver"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="psp_staff_profile"
    )
    psp = models.ForeignKey(PSPCompany, on_delete=models.CASCADE, related_name="staff")
    staff_role = models.CharField(max_length=20, choices=StaffRole.choices)
    vehicle_plate = models.CharField(max_length=25, blank=True)
    driver_license_no = models.CharField(max_length=50, blank=True)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.email} ({self.psp.name})"
