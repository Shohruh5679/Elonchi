import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone


def make_token():
    return secrets.token_urlsafe(24)


class TelegramVerificationToken(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="telegram_tokens",
    )
    token = models.CharField(max_length=96, unique=True, default=make_token)
    telegram_user_id = models.BigIntegerField(blank=True, null=True)
    telegram_username = models.CharField(max_length=128, blank=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user_id} token"

    @property
    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()

    def mark_used(self, telegram_user_id, telegram_username=""):
        self.telegram_user_id = telegram_user_id
        self.telegram_username = telegram_username or ""
        self.used_at = timezone.now()
        self.save(
            update_fields=[
                "telegram_user_id",
                "telegram_username",
                "used_at",
            ]
        )
