from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "organization_name", "license_or_badge_id", "is_active")
    list_filter = ("role", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "MetraVerify Profile",
            {"fields": ("role", "organization_name", "phone", "address", "license_or_badge_id", "jurisdiction")},
        ),
    )
