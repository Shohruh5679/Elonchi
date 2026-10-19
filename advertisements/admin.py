from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html

from .models import Advertisement, AdvertisementImage, Category, Report


class AdvertisementImageInline(admin.TabularInline):
    model = AdvertisementImage
    extra = 0
    fields = ("preview", "image", "is_main", "order")
    readonly_fields = ("preview",)

    def preview(self, obj):
        if obj.display_url:
            return format_html(
                '<img src="{}" style="width:72px;height:72px;object-fit:cover;border-radius:8px;" />',
                obj.display_url,
            )
        return "-"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "kind", "sort_order", "is_active")
    list_filter = ("is_active", "kind")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "title",
        "owner",
        "owner_public_id",
        "owner_publish_access",
        "region",
        "city",
        "status",
        "is_premium",
        "premium_until",
        "created_at",
    )
    list_filter = (
        "status",
        "owner__profile__can_publish_ads",
        "is_premium",
        "region",
        "category",
        "created_at",
    )
    search_fields = (
        "contact_name",
        "title",
        "owner__profile__public_id",
        "owner__username",
        "phone",
        "telegram",
    )
    readonly_fields = (
        "views_count",
        "likes_count",
        "favorites_count",
        "created_at",
        "updated_at",
        "published_at",
    )
    inlines = [AdvertisementImageInline]
    actions = [
        "approve_ads",
        "reject_ads",
        "block_ads",
        "archive_ads",
        "make_premium_7_days",
    ]

    fieldsets = (
        ("E'lon", {"fields": ("owner", "title", "category", "listing_type", "short_description", "description", "condition")}),
        ("Narx", {"fields": ("price", "currency", "price_unit", "negotiable")}),
        ("Uy-joy", {"fields": ("property_area", "rooms")}),
        ("Transport", {"fields": ("vehicle_make", "vehicle_model", "vehicle_year", "mileage")}),
        ("Manzil va aloqa", {"fields": ("contact_name", "region", "city", "phone", "telegram", "contact_method")}),
        ("Moderatsiya", {"fields": ("status", "rejection_reason", "published_at")}),
        ("Premium va statistika", {"fields": ("is_premium", "premium_until", "views_count", "likes_count", "favorites_count")}),
        ("Sana", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("owner", "owner__profile", "category")
            .prefetch_related("images")
        )

    def image_preview(self, obj):
        image = obj.main_image
        if image and image.display_url:
            return format_html(
                '<img src="{}" style="width:58px;height:58px;object-fit:cover;border-radius:10px;" />',
                image.display_url,
            )
        return "-"

    image_preview.short_description = "Rasm"

    @admin.display(ordering="owner__profile__public_id", description="Owner ID")
    def owner_public_id(self, obj):
        profile = getattr(obj.owner, "profile", None)
        return profile.public_id if profile else "-"

    @admin.display(boolean=True, ordering="owner__profile__can_publish_ads", description="ID ruxsat")
    def owner_publish_access(self, obj):
        profile = getattr(obj.owner, "profile", None)
        return bool(profile and profile.can_publish_ads)

    def save_model(self, request, obj, form, change):
        if obj.status == Advertisement.Status.APPROVED and not obj.published_at:
            obj.published_at = timezone.now()
        super().save_model(request, obj, form, change)
        if obj.status == Advertisement.Status.APPROVED:
            profile = getattr(obj.owner, "profile", None)
            if profile and not profile.can_publish_ads:
                profile.grant_ad_publish_permission(request.user)

    @admin.action(description="Tanlanganlarni tasdiqlash")
    def approve_ads(self, request, queryset):
        for ad in queryset:
            ad.approve(request.user)
        self.message_user(request, f"{queryset.count()} ta e'lon tasdiqlandi va egalariga ID ruxsat berildi.")

    @admin.action(description="Tanlanganlarni rad etish")
    def reject_ads(self, request, queryset):
        queryset.update(
            status=Advertisement.Status.REJECTED,
            rejection_reason="Admin tomonidan rad etildi.",
        )

    @admin.action(description="Tanlanganlarni bloklash")
    def block_ads(self, request, queryset):
        queryset.update(status=Advertisement.Status.BLOCKED)

    @admin.action(description="Tanlanganlarni arxivlash")
    def archive_ads(self, request, queryset):
        queryset.update(status=Advertisement.Status.ARCHIVED)

    @admin.action(description="7 kunga premium qilish")
    def make_premium_7_days(self, request, queryset):
        queryset.update(
            is_premium=True,
            premium_until=timezone.now() + timezone.timedelta(days=7),
        )


@admin.register(AdvertisementImage)
class AdvertisementImageAdmin(admin.ModelAdmin):
    list_display = ("preview", "advertisement", "is_main", "order", "created_at")
    list_filter = ("is_main", "created_at")
    search_fields = ("advertisement__title",)
    readonly_fields = ("preview", "created_at")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("advertisement")

    def preview(self, obj):
        if obj.display_url:
            return format_html(
                '<img src="{}" style="width:72px;height:72px;object-fit:cover;border-radius:8px;" />',
                obj.display_url,
            )
        return "-"


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("advertisement", "reason", "reporter", "created_at")
    list_filter = ("reason", "created_at")
    search_fields = ("advertisement__title", "reporter__username", "comment")
    readonly_fields = ("created_at",)
