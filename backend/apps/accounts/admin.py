from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ResidentProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "first_name", "last_name", "role", "is_active")
    list_filter = ("role", "is_active")
    ordering = ("email",)
    fieldsets = BaseUserAdmin.fieldsets + (("Platform Role", {"fields": ("phone", "role")}),)


@admin.register(ResidentProfile)
class ResidentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "estate", "unit_label", "created_at")
    search_fields = ("user__email", "estate__name", "unit_label")
