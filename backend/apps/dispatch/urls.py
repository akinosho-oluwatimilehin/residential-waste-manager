from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DispatchRunViewSet, DispatchStopViewSet

router = DefaultRouter()
router.register("runs", DispatchRunViewSet, basename="dispatch-run")
router.register("stops", DispatchStopViewSet, basename="dispatch-stop")

urlpatterns = [
    path("", include(router.urls)),
]
