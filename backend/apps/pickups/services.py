from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_audit
from apps.psp.models import PSPZoneAssignment

from .models import PickupRequest

ALLOWED_PICKUP_TRANSITIONS = {
    PickupRequest.Status.PENDING: {
        PickupRequest.Status.ASSIGNED,
        PickupRequest.Status.CANCELLED,
    },
    PickupRequest.Status.ASSIGNED: {
        PickupRequest.Status.EN_ROUTE,
        PickupRequest.Status.CANCELLED,
    },
    PickupRequest.Status.EN_ROUTE: {
        PickupRequest.Status.ARRIVED,
        PickupRequest.Status.SKIPPED,
    },
    PickupRequest.Status.ARRIVED: {
        PickupRequest.Status.COLLECTED,
        PickupRequest.Status.SKIPPED,
    },
    PickupRequest.Status.COLLECTED: set(),
    PickupRequest.Status.SKIPPED: set(),
    PickupRequest.Status.CANCELLED: set(),
}


def resolve_active_psp_for_zone(zone):
    """Find the active PSP operator assigned to the given Lagos zone."""
    assignment = (
        PSPZoneAssignment.objects.filter(zone=zone, is_active=True, psp__is_active=True)
        .select_related("psp")
        .order_by("-effective_from")
        .first()
    )
    return assignment.psp if assignment else None


@transaction.atomic
def create_pickup_request(*, resident_profile, validated_data, actor, ip_address=None) -> PickupRequest:
    """Create a resident pickup request, inheriting estate/zone/PSP routing defaults."""
    estate = resident_profile.estate
    zone = estate.zone
    requested_psp = validated_data.pop("psp", None)
    if requested_psp is not None:
        is_allowed = PSPZoneAssignment.objects.filter(
            zone=zone, psp=requested_psp, is_active=True, psp__is_active=True
        ).exists()
        if not is_allowed:
            raise ValidationError(
                f"{requested_psp.name} is not assigned to your zone ({zone.name})."
            )
        psp = requested_psp
    else:
        psp = resolve_active_psp_for_zone(zone)

    pickup_lat = validated_data.pop("pickup_lat", None) or resident_profile.lat or estate.center_lat
    pickup_lng = validated_data.pop("pickup_lng", None) or resident_profile.lng or estate.center_lng

    pickup = PickupRequest.objects.create(
        resident=resident_profile,
        estate=estate,
        zone=zone,
        psp=psp,
        pickup_lat=pickup_lat,
        pickup_lng=pickup_lng,
        **validated_data,
    )
    record_audit(
        actor=actor,
        action="pickup.created",
        entity_type="PickupRequest",
        entity_id=pickup.id,
        changes={
            "estate_id": estate.id,
            "zone_id": zone.id,
            "psp_id": psp.id if psp else None,
            "waste_type": pickup.waste_type,
        },
        ip_address=ip_address,
    )
    return pickup


@transaction.atomic
def transition_pickup_status(*, pickup: PickupRequest, new_status: str, actor, ip_address=None, reason: str = "") -> PickupRequest:
    """Enforce state machine transitions on a PickupRequest and record an audit log."""
    old_status = pickup.status
    allowed = ALLOWED_PICKUP_TRANSITIONS.get(old_status, set())
    if new_status not in allowed:
        raise ValidationError(
            f"Cannot transition pickup from '{old_status}' to '{new_status}'."
        )

    pickup.status = new_status
    if reason:
        metadata = dict(pickup.metadata or {})
        metadata["status_reason"] = reason
        pickup.metadata = metadata
    pickup.save(update_fields=["status", "metadata", "updated_at"])

    record_audit(
        actor=actor,
        action=f"pickup.{new_status}",
        entity_type="PickupRequest",
        entity_id=pickup.id,
        changes={"from": old_status, "to": new_status, "reason": reason},
        ip_address=ip_address,
    )
    return pickup
