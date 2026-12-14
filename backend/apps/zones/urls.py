from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import EstateViewSet, LGAViewSet, ZoneViewSet

router = DefaultRouter()
router.register("lgas", LGAViewSet, basename="lga")
router.register("zones", ZoneViewSet, basename="zone")
router.register("estates", EstateViewSet, basename="estate")

urlpatterns = [
    path("", include(router.urls)),
]
