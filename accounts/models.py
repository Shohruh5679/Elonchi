from django.conf import settings
from django.db import models
from django.utils import timezone

from .validators import validate_uz_phone
from core.images import sanitize_image


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    public_id = models.CharField(
        max_length=16,
        unique=True,
        db_index=True,
        blank=True,
        verbose_name="Foydalanuvchi ID",
    )
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", blank=True, null=True)
    phone = models.CharField(
        max_length=13,
        unique=True,
        blank=True,
        null=True,
        validators=[validate_uz_phone],
    )
    telegram = models.CharField(max_length=64, blank=True)
    telegram_verified = models.BooleanField(default=False)
    telegram_user_id = models.BigIntegerField(unique=True, blank=True, null=True, editable=False)
    can_publish_ads = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name="Anketani hammaga ko'rsatish ruxsati",
    )
    publish_permission_granted_at = models.DateTimeField(blank=True, null=True)
    publish_permission_granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="granted_ad_publish_permissions",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.user.get_username()

    def save(self, *args, **kwargs):
        if self.avatar and not self.avatar._committed:
            self.avatar = sanitize_image(self.avatar)
        if not self.public_id and self.user_id:
            self.public_id = self.build_public_id(self.user_id)
        super().save(*args, **kwargs)

    @staticmethod
    def build_public_id(user_id):
        return f"UZQIZLAR{user_id:06d}"

    def grant_ad_publish_permission(self, admin_user=None):
        self.can_publish_ads = True
        self.publish_permission_granted_at = timezone.now()
        self.publish_permission_granted_by = admin_user if getattr(admin_user, "is_authenticated", False) else None
        self.save(
            update_fields=[
                "can_publish_ads",
                "publish_permission_granted_at",
                "publish_permission_granted_by",
                "updated_at",
            ]
        )

    def revoke_ad_publish_permission(self):
        self.can_publish_ads = False
        self.publish_permission_granted_at = None
        self.publish_permission_granted_by = None
        self.save(
            update_fields=[
                "can_publish_ads",
                "publish_permission_granted_at",
                "publish_permission_granted_by",
                "updated_at",
            ]
        )
