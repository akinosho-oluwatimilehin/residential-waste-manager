from django.conf import settings
from django.db import models


class Complaint(models.Model):
    """Resident complaint or service dispute tied to a zone/PSP and optional pickup."""

    class Category(models.TextChoices):
        MISSED_PICKUP = "missed_pickup", "Missed Pickup"
        LATE_COLLECTION = "late_collection", "Late Collection"
        DRIVER_CONDUCT = "driver_conduct", "Driver Conduct"
        BILLING_DISPUTE = "billing_dispute", "Service / Billing Dispute"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        UNDER_REVIEW = "under_review", "Under Review"
        RESOLVED = "resolved", "Resolved"
        ESCALATED = "escalated", "Escalated to Admin"
        CLOSED = "closed", "Closed"

    resident = models.ForeignKey(
        "accounts.ResidentProfile", on_delete=models.CASCADE, related_name="complaints"
    )
    pickup_request = models.ForeignKey(
        "pickups.PickupRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints",
    )
    zone = models.ForeignKey("zones.Zone", on_delete=models.PROTECT, related_name="complaints")
    psp = models.ForeignKey(
        "psp.PSPCompany",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints",
    )
    category = models.CharField(
        max_length=30, choices=Category.choices, default=Category.MISSED_PICKUP
    )
    subject = models.CharField(max_length=160)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_complaints",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "zone"]),
            models.Index(fields=["psp", "status"]),
        ]

    def __str__(self):
        return f"Complaint #{self.id} - {self.subject} ({self.status})"
