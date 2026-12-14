import csv

from django.db.models import Count, Q
from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrPSPManager, IsAdminRole
from apps.complaints.models import Complaint
from apps.dispatch.models import DispatchRun
from apps.pickups.models import PickupRequest

from .models import AuditLog
from .serializers import AuditLogSerializer


def _filtered_report_querysets(request):
    """Apply shared date/zone/psp filters and role scoping for monitoring reports."""
    pickups = PickupRequest.objects.select_related("zone", "psp", "estate", "resident__user")
    complaints = Complaint.objects.select_related("zone", "psp")
    runs = DispatchRun.objects.select_related("zone", "psp")

    user = request.user
    if user.role == "psp_manager" and hasattr(user, "psp_staff_profile"):
        psp = user.psp_staff_profile.psp
        pickups = pickups.filter(psp=psp)
        complaints = complaints.filter(psp=psp)
        runs = runs.filter(psp=psp)

    date_from = request.query_params.get("date_from")
    date_to = request.query_params.get("date_to")
    zone_id = request.query_params.get("zone")
    psp_id = request.query_params.get("psp")

    if date_from:
        pickups = pickups.filter(preferred_date__gte=date_from)
        complaints = complaints.filter(created_at__date__gte=date_from)
        runs = runs.filter(run_date__gte=date_from)
    if date_to:
        pickups = pickups.filter(preferred_date__lte=date_to)
        complaints = complaints.filter(created_at__date__lte=date_to)
        runs = runs.filter(run_date__lte=date_to)
    if zone_id:
        pickups = pickups.filter(zone_id=zone_id)
        complaints = complaints.filter(zone_id=zone_id)
        runs = runs.filter(zone_id=zone_id)
    if psp_id and (user.role == "admin" or user.is_superuser):
        pickups = pickups.filter(psp_id=psp_id)
        complaints = complaints.filter(psp_id=psp_id)
        runs = runs.filter(psp_id=psp_id)

    return pickups, complaints, runs


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only endpoint for admins to monitor platform operations and audit trails."""

    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["entity_type", "action", "actor"]
    search_fields = ["action", "entity_type", "entity_id", "actor__email"]


class MonitoringReportView(APIView):
    """Aggregated operational KPIs by status, zone, PSP, and complaints."""

    permission_classes = [IsAdminOrPSPManager]

    def get(self, request):
        pickups, complaints, runs = _filtered_report_querysets(request)

        status_counts = dict(
            pickups.values("status").annotate(total=Count("id")).values_list("status", "total")
        )
        total_pickups = sum(status_counts.values())
        collected = status_counts.get(PickupRequest.Status.COLLECTED, 0)
        completion_rate = round((collected / total_pickups) * 100, 1) if total_pickups else 0.0

        complaint_counts = dict(
            complaints.values("status").annotate(total=Count("id")).values_list("status", "total")
        )
        run_counts = dict(
            runs.values("status").annotate(total=Count("id")).values_list("status", "total")
        )

        by_zone = list(
            pickups.values("zone_id", "zone__name")
            .annotate(
                total=Count("id"),
                collected=Count("id", filter=Q(status=PickupRequest.Status.COLLECTED)),
                pending=Count("id", filter=Q(status=PickupRequest.Status.PENDING)),
                skipped=Count("id", filter=Q(status=PickupRequest.Status.SKIPPED)),
            )
            .order_by("zone__name")
        )

        by_psp = list(
            pickups.values("psp_id", "psp__name")
            .annotate(
                total=Count("id"),
                collected=Count("id", filter=Q(status=PickupRequest.Status.COLLECTED)),
                pending=Count("id", filter=Q(status=PickupRequest.Status.PENDING)),
                skipped=Count("id", filter=Q(status=PickupRequest.Status.SKIPPED)),
            )
            .order_by("psp__name")
        )

        return Response(
            {
                "total_pickups": total_pickups,
                "completion_rate_pct": completion_rate,
                "pickups_by_status": status_counts,
                "complaints_total": sum(complaint_counts.values()),
                "complaints_by_status": complaint_counts,
                "dispatch_runs_total": sum(run_counts.values()),
                "dispatch_runs_by_status": run_counts,
                "by_zone": by_zone,
                "by_psp": by_psp,
            }
        )


class MonitoringReportExportView(APIView):
    """Export filtered pickup collection records as a downloadable CSV report."""

    permission_classes = [IsAdminOrPSPManager]

    def get(self, request):
        pickups, _, _ = _filtered_report_querysets(request)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="lagos_waste_report.csv"'

        writer = csv.writer(response)
        writer.writerow(
            [
                "Pickup ID",
                "Preferred Date",
                "Time Window",
                "Estate",
                "Zone",
                "PSP",
                "Resident",
                "Waste Type",
                "Bags",
                "Status",
                "Created At",
            ]
        )
        for p in pickups.order_by("-preferred_date", "-id"):
            writer.writerow(
                [
                    p.id,
                    p.preferred_date,
                    p.time_window,
                    p.estate.name,
                    p.zone.name,
                    p.psp.name if p.psp else "Unassigned",
                    p.resident.user.get_full_name() or p.resident.user.email,
                    p.waste_type,
                    p.bag_count_est,
                    p.status,
                    p.created_at.isoformat(),
                ]
            )
        return response
