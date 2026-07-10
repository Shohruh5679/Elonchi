from django.contrib import admin

from .models import TelegramVerificationToken


@admin.register(TelegramVerificationToken)
class TelegramVerificationTokenAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "token",
        "telegram_user_id",
        "telegram_username",
        "expires_at",
        "used_at",
        "created_at",
    )
    list_filter = ("used_at", "expires_at", "created_at")
    search_fields = ("user__username", "token", "telegram_username")
    readonly_fields = ("token", "created_at")
