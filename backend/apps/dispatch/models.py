from django.db import models


class DispatchRun(models.Model):
    """A collection route batch assigned by a PSP manager to a driver."""

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    psp = models.ForeignKey(
        "psp.PSPCompany", on_delete=models.CASCADE, related_name="dispatch_runs"
    )
    driver = models.ForeignKey(
        "psp.PSPStaffProfile", on_delete=models.PROTECT, related_name="dispatch_runs"
    )
    zone = models.ForeignKey("zones.Zone", on_delete=models.PROTECT, related_name="dispatch_runs")
    run_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    route_geojson = models.JSONField(null=True, blank=True)
    route_steps = models.JSONField(default=list, blank=True)
    total_distance_m = models.FloatField(default=0.0)
    estimated_duration_s = models.FloatField(default=0.0)
    current_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    current_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_source = models.CharField(max_length=20, blank=True, default="")
    location_updated_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-run_date", "-created_at"]

    def __str__(self):
        return f"Run #{self.id} - {self.zone.name} ({self.status})"


class DispatchStop(models.Model):
    """Individual pickup stop along a driver's dispatch run."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        EN_ROUTE = "en_route", "En Route"
        ARRIVED = "arrived", "Arrived"
        COLLECTED = "collected", "Collected"
        SKIPPED = "skipped", "Skipped"

    dispatch_run = models.ForeignKey(
        DispatchRun, on_delete=models.CASCADE, related_name="stops"
    )
    pickup_request = models.OneToOneField(
        "pickups.PickupRequest", on_delete=models.PROTECT, related_name="dispatch_stop"
    )
    stop_sequence = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    driver_notes = models.TextField(blank=True)
    arrived_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["stop_sequence"]
        unique_together = [("dispatch_run", "stop_sequence")]

    def __str__(self):
        return f"Stop #{self.stop_sequence} (Run #{self.dispatch_run_id})"
