from django.contrib import admin

from users.models import CustomUser


@admin.register(CustomUser)
class UsersAdmin(admin.ModelAdmin):
    """Настройки отображения пользователей в админ-панели."""

    list_display = (
        "id",
        "full_name",
        "email",
        "phone_number",
        "is_employer",
        "is_active",
        "is_staff",
        "created_at",
    )
    list_filter = ("is_employer", "is_active", "is_staff", "is_deleted")
    search_fields = ("email", "full_name", "username")
    ordering = ("id",)
    readonly_fields = ("created_at", "updated_at")
