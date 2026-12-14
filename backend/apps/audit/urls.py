from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AuditLogViewSet, MonitoringReportExportView, MonitoringReportView

router = DefaultRouter()
router.register("logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("reports/", MonitoringReportView.as_view(), name="monitoring-report"),
    path("reports/export/", MonitoringReportExportView.as_view(), name="monitoring-report-export"),
    path("", include(router.urls)),
]
