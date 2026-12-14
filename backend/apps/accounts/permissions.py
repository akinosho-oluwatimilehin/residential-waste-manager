from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    """Base permission checking authenticated user's role membership."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.role in self.allowed_roles)
        )


class IsAdminRole(HasRole):
    allowed_roles = ("admin",)


class IsPSPManagerRole(HasRole):
    allowed_roles = ("psp_manager",)


class IsDriverRole(HasRole):
    allowed_roles = ("driver",)


class IsResidentRole(HasRole):
    allowed_roles = ("resident",)


class IsAdminOrPSPManager(HasRole):
    allowed_roles = ("admin", "psp_manager")
