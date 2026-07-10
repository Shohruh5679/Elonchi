from django.contrib import admin

from .models import PremiumOrder, PremiumPackage


@admin.register(PremiumPackage)
class PremiumPackageAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "days",
        "price",
        "daily_price_display",
        "is_active",
    )
    list_editable = ("days", "price", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    prepopulated_fields = {"code": ("name",)}
    actions = ("activate_packages", "deactivate_packages")
    fieldsets = (
        (
            "Tarif rejasi",
            {
                "fields": (
                    "name",
                    "code",
                    "days",
                    "price",
                    "is_active",
                )
            },
        ),
    )

    @admin.display(description="Kuniga")
    def daily_price_display(self, obj):
        return f"{obj.formatted_daily_average_price} so'm"

    @admin.action(description="Tanlangan tariflarni yoqish")
    def activate_packages(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Tanlangan tariflarni o'chirish")
    def deactivate_packages(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(PremiumOrder)
class PremiumOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_code",
        "advertisement",
        "user",
        "created_by",
        "package",
        "status",
        "payment_method",
        "amount_paid",
        "payment_confirmed_at",
        "activated_at",
        "expires_at",
        "created_at",
    )
    list_filter = ("status", "payment_method", "created_at")
    search_fields = (
        "order_code",
        "advertisement__title",
        "user__username",
        "created_by__username",
        "payment_note",
        "admin_note",
    )
    readonly_fields = (
        "order_code",
        "provider_payload",
        "created_at",
        "activated_at",
        "expires_at",
    )
    actions = ["mark_review", "activate_orders", "cancel_orders"]

    fieldsets = (
        (
            "Buyurtma",
            {
                "fields": (
                    "order_code",
                    "user",
                    "created_by",
                    "advertisement",
                    "package",
                    "status",
                )
            },
        ),
        (
            "To'lov",
            {
                "fields": (
                    "provider",
                    "payment_method",
                    "amount_paid",
                    "payment_note",
                    "admin_note",
                    "payment_confirmed_at",
                )
            },
        ),
        ("Texnik", {"fields": ("provider_payload", "created_at", "activated_at", "expires_at")}),
    )

    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        if obj.advertisement_id and not obj.user_id:
            obj.user = obj.advertisement.owner
        super().save_model(request, obj, form, change)

    @admin.action(description="Admin tekshiruviga o'tkazish")
    def mark_review(self, request, queryset):
        for order in queryset.exclude(status=PremiumOrder.Status.PAID):
            order.mark_review()

    @admin.action(description="Tanlangan buyurtmalarni aktiv qilish")
    def activate_orders(self, request, queryset):
        for order in queryset:
            order.activate()

    @admin.action(description="Tanlangan buyurtmalarni bekor qilish")
    def cancel_orders(self, request, queryset):
        queryset.exclude(status=PremiumOrder.Status.PAID).update(
            status=PremiumOrder.Status.CANCELLED
        )
