from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PSPCompanyViewSet, PSPStaffViewSet, PSPZoneAssignmentViewSet

router = DefaultRouter()
router.register("companies", PSPCompanyViewSet, basename="psp-company")
router.register("zone-assignments", PSPZoneAssignmentViewSet, basename="psp-zone-assignment")
router.register("staff", PSPStaffViewSet, basename="psp-staff")

urlpatterns = [
    path("", include(router.urls)),
]
