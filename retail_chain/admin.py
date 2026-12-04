from django.contrib import admin

from retail_chain.models import ChainLink, Product


@admin.register(ChainLink)
class ChainAdmin(admin.ModelAdmin):
    """Отображение модели звена торговой сети в админ-панели."""

    list_display = (
        "name",
        "person",
        "level",
        "email",
        "country",
        "city",
        "where_my_money",
        "created_at",
        "is_deleted",
    )

    list_filter = (
        "country",
        "city",
        "is_deleted",
    )
    search_fields = ("name", "city", "email")
    readonly_fields = ("created_at", "updated_at")

    @admin.action(description="Задолженность снята!")
    def debt_closed(self, request, queryset):
        """Снятие задолженности."""
        count = queryset.update(where_my_money=0)
        self.message_user(request, f"Сняли задолженность у {count} участников.")

    actions = [debt_closed]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Отображение продукта в админ-панели."""

    list_display = [
        "name",
        "price",
        "created_at",
        "is_deleted",
    ]
    list_filter = ("is_deleted",)
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")
