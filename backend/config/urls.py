from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


def health_check(_request):
    """Lightweight liveness probe for local checks and deployment."""
    return JsonResponse({"status": "ok", "service": "lagos-waste-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/zones/", include("apps.zones.urls")),
    path("api/v1/psp/", include("apps.psp.urls")),
    path("api/v1/pickups/", include("apps.pickups.urls")),
    path("api/v1/dispatch/", include("apps.dispatch.urls")),
    path("api/v1/complaints/", include("apps.complaints.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
]
