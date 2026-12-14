from django.db import models


class PickupRequest(models.Model):
    """Household waste pickup request submitted by a resident."""

    class WasteType(models.TextChoices):
        GENERAL = "general", "General Household Waste"
        RECYCLABLE = "recyclable", "Recyclables (Plastics/Cans/Paper)"
        ORGANIC = "organic", "Organic / Food Waste"
        BULKY = "bulky", "Bulky Waste"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ASSIGNED = "assigned", "Assigned to Dispatch"
        EN_ROUTE = "en_route", "Driver En Route"
        ARRIVED = "arrived", "Driver Arrived"
        COLLECTED = "collected", "Collected"
        SKIPPED = "skipped", "Skipped"
        CANCELLED = "cancelled", "Cancelled"

    resident = models.ForeignKey(
        "accounts.ResidentProfile", on_delete=models.CASCADE, related_name="pickup_requests"
    )
    estate = models.ForeignKey("zones.Estate", on_delete=models.PROTECT, related_name="pickups")
    zone = models.ForeignKey("zones.Zone", on_delete=models.PROTECT, related_name="pickups")
    psp = models.ForeignKey(
        "psp.PSPCompany",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pickup_requests",
    )
    waste_type = models.CharField(
        max_length=20, choices=WasteType.choices, default=WasteType.GENERAL
    )
    bag_count_est = models.PositiveSmallIntegerField(default=1)
    preferred_date = models.DateField()
    time_window = models.CharField(max_length=40, default="08:00-12:00")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    pickup_lat = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_lng = models.DecimalField(max_digits=9, decimal_places=6)
    notes = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["zone", "status"]),
            models.Index(fields=["psp", "status"]),
            models.Index(fields=["preferred_date"]),
        ]

    def __str__(self):
        return f"Pickup #{self.id} ({self.estate.name} - {self.status})"
