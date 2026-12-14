from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import record_audit
from apps.pickups.models import PickupRequest
from apps.pickups.services import transition_pickup_status
from apps.psp.models import PSPStaffProfile

from .models import DispatchRun, DispatchStop
from .routing import OSRMRoutingProvider

STOP_TO_PICKUP_STATUS = {
    DispatchStop.Status.EN_ROUTE: PickupRequest.Status.EN_ROUTE,
    DispatchStop.Status.ARRIVED: PickupRequest.Status.ARRIVED,
    DispatchStop.Status.COLLECTED: PickupRequest.Status.COLLECTED,
    DispatchStop.Status.SKIPPED: PickupRequest.Status.SKIPPED,
}

ALLOWED_STOP_TRANSITIONS = {
    DispatchStop.Status.PENDING: {
        DispatchStop.Status.EN_ROUTE,
        DispatchStop.Status.ARRIVED,
        DispatchStop.Status.SKIPPED,
    },
    DispatchStop.Status.EN_ROUTE: {
        DispatchStop.Status.ARRIVED,
        DispatchStop.Status.SKIPPED,
    },
    DispatchStop.Status.ARRIVED: {
        DispatchStop.Status.COLLECTED,
        DispatchStop.Status.SKIPPED,
    },
    DispatchStop.Status.COLLECTED: set(),
    DispatchStop.Status.SKIPPED: set(),
}


@transaction.atomic
def create_dispatch_run(
    *,
    psp,
    driver: PSPStaffProfile,
    zone,
    run_date,
    pickup_ids: list[int],
    actor,
    ip_address: str | None = None,
    routing_provider=None,
) -> DispatchRun:
    """Create a sequenced dispatch run for a driver and compute its OSRM route."""
    if not pickup_ids:
        raise ValidationError("At least one pickup request is required to build a dispatch run.")
    if driver.psp_id != psp.id or driver.staff_role != PSPStaffProfile.StaffRole.DRIVER:
        raise ValidationError("Selected driver does not belong to this PSP company.")

    pickups_by_id = {
        p.id: p
        for p in PickupRequest.objects.select_for_update()
        .select_related("estate", "zone")
        .filter(id__in=pickup_ids)
    }
    if len(pickups_by_id) != len(set(pickup_ids)):
        raise ValidationError("One or more pickup requests were not found.")

    ordered_pickups = [pickups_by_id[pid] for pid in pickup_ids]
    for pickup in ordered_pickups:
        if pickup.status != PickupRequest.Status.PENDING:
            raise ValidationError(f"Pickup #{pickup.id} is not pending (status: {pickup.status}).")
        if pickup.zone_id != zone.id:
            raise ValidationError(f"Pickup #{pickup.id} belongs to zone {pickup.zone.name}, not {zone.name}.")
        if pickup.psp_id and pickup.psp_id != psp.id:
            raise ValidationError(f"Pickup #{pickup.id} is assigned to a different PSP.")

    waypoints: list[tuple[float, float]] = []
    if psp.depot_lat is not None and psp.depot_lng is not None:
        waypoints.append((float(psp.depot_lat), float(psp.depot_lng)))
    for pickup in ordered_pickups:
        waypoints.append((float(pickup.pickup_lat), float(pickup.pickup_lng)))

    provider = routing_provider or OSRMRoutingProvider()
    route = provider.calculate_route(waypoints)

    run = DispatchRun.objects.create(
        psp=psp,
        driver=driver,
        zone=zone,
        run_date=run_date,
        route_geojson=route.geojson,
        route_steps=route.steps,
        total_distance_m=route.distance_m,
        estimated_duration_s=route.duration_s,
    )

    for seq, pickup in enumerate(ordered_pickups, start=1):
        if pickup.psp_id is None:
            pickup.psp = psp
            pickup.save(update_fields=["psp"])
        transition_pickup_status(
            pickup=pickup,
            new_status=PickupRequest.Status.ASSIGNED,
            actor=actor,
            ip_address=ip_address,
        )
        DispatchStop.objects.create(
            dispatch_run=run,
            pickup_request=pickup,
            stop_sequence=seq,
        )

    record_audit(
        actor=actor,
        action="dispatch.run_created",
        entity_type="DispatchRun",
        entity_id=run.id,
        changes={
            "psp_id": psp.id,
            "driver_id": driver.id,
            "zone_id": zone.id,
            "pickup_ids": pickup_ids,
            "route_provider": route.provider,
        },
        ip_address=ip_address,
    )
    return run


@transaction.atomic
def start_dispatch_run(*, run: DispatchRun, actor, ip_address: str | None = None) -> DispatchRun:
    """Transition a planned dispatch run into active execution."""
    if run.status != DispatchRun.Status.PLANNED:
        raise ValidationError(f"Only planned runs can be started (current status: {run.status}).")
    run.status = DispatchRun.Status.IN_PROGRESS
    run.started_at = timezone.now()
    run.save(update_fields=["status", "started_at"])

    record_audit(
        actor=actor,
        action="dispatch.run_started",
        entity_type="DispatchRun",
        entity_id=run.id,
        changes={"status": run.status},
        ip_address=ip_address,
    )
    return run


@transaction.atomic
def update_stop_status(
    *,
    stop: DispatchStop,
    new_status: str,
    actor,
    ip_address: str | None = None,
    driver_notes: str = "",
) -> DispatchStop:
    """Update a dispatch stop, sync its pickup request, and auto-complete the run if done."""
    allowed = ALLOWED_STOP_TRANSITIONS.get(stop.status, set())
    if new_status not in allowed:
        raise ValidationError(f"Cannot transition stop from '{stop.status}' to '{new_status}'.")

    run = stop.dispatch_run
    if run.status == DispatchRun.Status.PLANNED:
        run.status = DispatchRun.Status.IN_PROGRESS
        run.started_at = timezone.now()
        run.save(update_fields=["status", "started_at"])

    now = timezone.now()
    stop.status = new_status
    if driver_notes:
        stop.driver_notes = driver_notes
    if new_status == DispatchStop.Status.ARRIVED:
        stop.arrived_at = now
    if new_status in (DispatchStop.Status.COLLECTED, DispatchStop.Status.SKIPPED):
        stop.completed_at = now
    stop.save()

    pickup_status = STOP_TO_PICKUP_STATUS[new_status]
    transition_pickup_status(
        pickup=stop.pickup_request,
        new_status=pickup_status,
        actor=actor,
        ip_address=ip_address,
        reason=driver_notes,
    )

    remaining = run.stops.exclude(
        status__in=[DispatchStop.Status.COLLECTED, DispatchStop.Status.SKIPPED]
    ).exists()
    if not remaining:
        run.status = DispatchRun.Status.COMPLETED
        run.completed_at = now
        run.save(update_fields=["status", "completed_at"])

    record_audit(
        actor=actor,
        action=f"dispatch.stop_{new_status}",
        entity_type="DispatchStop",
        entity_id=stop.id,
        changes={"dispatch_run_id": run.id, "pickup_id": stop.pickup_request_id},
        ip_address=ip_address,
    )
    return stop


@transaction.atomic
def update_driver_location(
    *,
    run: DispatchRun,
    lat,
    lng,
    source: str,
    actor,
    ip_address: str | None = None,
) -> DispatchRun:
    """Persist a driver's dynamic GPS or static manual web location update."""
    run.current_lat = lat
    run.current_lng = lng
    run.location_source = source
    run.location_updated_at = timezone.now()
    run.save(update_fields=["current_lat", "current_lng", "location_source", "location_updated_at"])

    record_audit(
        actor=actor,
        action="dispatch.location_updated",
        entity_type="DispatchRun",
        entity_id=run.id,
        changes={"lat": str(lat), "lng": str(lng), "source": source},
        ip_address=ip_address,
    )
    return run
