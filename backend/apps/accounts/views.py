from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.audit.services import get_client_ip, record_audit

from .permissions import IsAdminRole
from .models import User
from .serializers import (
    ProfileUpdateSerializer,
    ResidentRegisterSerializer,
    UserSummarySerializer,
)


class ResidentRegisterView(generics.CreateAPIView):
    """Public registration endpoint for Lagos estate residents."""

    permission_classes = [permissions.AllowAny]
    serializer_class = ResidentRegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        record_audit(
            actor=user,
            action="resident.registered",
            entity_type="User",
            entity_id=user.id,
            changes={"email": user.email},
            ip_address=get_client_ip(request),
        )
        return Response(UserSummarySerializer(user).data, status=status.HTTP_201_CREATED)


class MeView(APIView):
    """Return or update profile details and role context for the authenticated user."""

    def get(self, request):
        return Response(UserSummarySerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            instance=request.user,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        record_audit(
            actor=user,
            action="account.profile_updated",
            entity_type="User",
            entity_id=user.id,
            changes={"updated_fields": list(serializer.validated_data.keys())},
            ip_address=get_client_ip(request),
        )
        return Response(UserSummarySerializer(user).data)


class AdminUserListView(generics.ListAPIView):
    """List users for platform administration."""

    queryset = User.objects.select_related(
        "resident_profile__estate", "psp_staff_profile__psp"
    ).order_by("-created_at")
    serializer_class = UserSummarySerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["role", "is_active"]
    search_fields = ["email", "first_name", "last_name", "phone"]


__all__ = [
    "ResidentRegisterView",
    "MeView",
    "AdminUserListView",
    "TokenObtainPairView",
    "TokenRefreshView",
]
