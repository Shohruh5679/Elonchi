from django.contrib import admin

from .models import AdvertisementView, Favorite, Like


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("user", "advertisement", "created_at")
    search_fields = ("user__username", "advertisement__title")
    list_filter = ("created_at",)


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "advertisement", "created_at")
    search_fields = ("user__username", "advertisement__title")
    list_filter = ("created_at",)


@admin.register(AdvertisementView)
class AdvertisementViewAdmin(admin.ModelAdmin):
    list_display = ("advertisement", "user", "ip_address", "session_key", "created_at")
    search_fields = ("advertisement__title", "user__username", "ip_address")
    list_filter = ("created_at",)
