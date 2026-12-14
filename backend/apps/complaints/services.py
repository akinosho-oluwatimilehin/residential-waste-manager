from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_audit
from apps.pickups.services import resolve_active_psp_for_zone

from .models import Complaint


@transaction.atomic
def create_complaint(*, resident_profile, validated_data, actor, ip_address=None) -> Complaint:
    """Create a resident complaint linked to their zone/PSP and optional pickup."""
    pickup = validated_data.get("pickup_request")
    if pickup and pickup.resident_id != resident_profile.id:
        raise ValidationError("You can only file complaints for your own pickup requests.")

    zone = pickup.zone if pickup else resident_profile.estate.zone
    psp = (pickup.psp if pickup and pickup.psp else None) or resolve_active_psp_for_zone(zone)

    complaint = Complaint.objects.create(
        resident=resident_profile,
        zone=zone,
        psp=psp,
        **validated_data,
    )
    record_audit(
        actor=actor,
        action="complaint.created",
        entity_type="Complaint",
        entity_id=complaint.id,
        changes={
            "category": complaint.category,
            "zone_id": zone.id,
            "psp_id": psp.id if psp else None,
            "pickup_request_id": pickup.id if pickup else None,
        },
        ip_address=ip_address,
    )
    return complaint


@transaction.atomic
def respond_to_complaint(
    *,
    complaint: Complaint,
    new_status: str,
    resolution_notes: str,
    actor,
    ip_address=None,
) -> Complaint:
    """Update complaint status and resolution notes with audit tracking."""
    old_status = complaint.status
    if old_status == Complaint.Status.CLOSED and actor.role != "admin" and not actor.is_superuser:
        raise ValidationError("Closed complaints can only be reopened by an admin.")

    complaint.status = new_status
    if resolution_notes:
        complaint.resolution_notes = resolution_notes
    if new_status in (Complaint.Status.RESOLVED, Complaint.Status.CLOSED):
        complaint.resolved_by = actor
        complaint.resolved_at = timezone.now()
    complaint.save()

    record_audit(
        actor=actor,
        action=f"complaint.{new_status}",
        entity_type="Complaint",
        entity_id=complaint.id,
        changes={"from": old_status, "to": new_status, "notes": resolution_notes},
        ip_address=ip_address,
    )
    return complaint
