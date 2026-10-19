import uuid

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from advertisements.models import Advertisement


def make_order_code():
    return uuid.uuid4().hex[:12].upper()


class PremiumPackage(models.Model):
    name = models.CharField(max_length=80)
    code = models.SlugField(max_length=80, unique=True)
    days = models.PositiveSmallIntegerField()
    price = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["days"]

    def __str__(self):
        return self.name

    @property
    def formatted_price(self):
        return f"{self.price:,}".replace(",", " ")

    @property
    def daily_average_price(self):
        if not self.days:
            return 0
        return round(self.price / self.days)

    @property
    def formatted_daily_average_price(self):
        return f"{self.daily_average_price:,}".replace(",", " ")


class PremiumOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "To'lov kutilmoqda"
        REVIEW = "review", "Admin tekshiruvida"
        TEST = "test", "Test rejim"
        PAID = "paid", "To'langan"
        CANCELLED = "cancelled", "Bekor qilingan"

    class PaymentMethod(models.TextChoices):
        ADMIN_MANUAL = "admin_manual", "Admin orqali"
        CASH = "cash", "Naqd"
        CARD = "card", "Karta"
        CLICK = "click", "Click"
        PAYME = "payme", "Payme"
        OTHER = "other", "Boshqa"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="created_premium_orders",
    )
    advertisement = models.ForeignKey(
        Advertisement,
        on_delete=models.CASCADE,
        related_name="premium_orders",
    )
    package = models.ForeignKey(PremiumPackage, on_delete=models.PROTECT)
    order_code = models.CharField(
        max_length=24,
        unique=True,
        editable=False,
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    provider = models.CharField(max_length=32, default="admin")
    payment_method = models.CharField(
        max_length=24,
        choices=PaymentMethod.choices,
        default=PaymentMethod.ADMIN_MANUAL,
    )
    amount_paid = models.PositiveIntegerField(default=0)
    payment_note = models.CharField(max_length=240, blank=True)
    admin_note = models.CharField(max_length=240, blank=True)
    provider_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    payment_confirmed_at = models.DateTimeField(blank=True, null=True)
    activated_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_code} - {self.package.code}"

    def save(self, *args, **kwargs):
        if not self.order_code:
            self.order_code = make_order_code()
        super().save(*args, **kwargs)

    @transaction.atomic
    def mark_review(self, telegram_user_id=None, telegram_username=""):
        locked = PremiumOrder.objects.select_for_update().get(pk=self.pk)
        self.__dict__.update(locked.__dict__)
        if self.status in {self.Status.PAID, self.Status.CANCELLED, self.Status.REVIEW}:
            return
        payload = self.provider_payload or {}
        if telegram_user_id:
            payload["telegram_user_id"] = telegram_user_id
        if telegram_username:
            payload["telegram_username"] = telegram_username
        self.provider_payload = payload
        self.status = self.Status.REVIEW
        self.payment_confirmed_at = timezone.now()
        self.save(
            update_fields=[
                "provider_payload",
                "status",
                "payment_confirmed_at",
            ]
        )

    @transaction.atomic
    def activate(self):
        locked = PremiumOrder.objects.select_for_update().get(pk=self.pk)
        if locked.activated_at or locked.status in {self.Status.PAID, self.Status.CANCELLED}:
            self.refresh_from_db()
            return
        # All orders for one advertisement serialize on the advertisement row.
        ad = Advertisement.objects.select_for_update().get(pk=locked.advertisement_id)
        self.__dict__.update(locked.__dict__)
        now = timezone.now()
        self.status = self.Status.PAID
        self.provider = "admin"
        self.activated_at = now
        starts_at = max(now, ad.premium_until) if ad.premium_active else now
        self.expires_at = starts_at + timezone.timedelta(days=self.package.days)
        if not self.amount_paid:
            self.amount_paid = self.package.price
        if not self.payment_confirmed_at:
            self.payment_confirmed_at = now
        self.save(
            update_fields=[
                "status",
                "provider",
                "amount_paid",
                "payment_confirmed_at",
                "activated_at",
                "expires_at",
            ]
        )
        Advertisement.objects.filter(pk=self.advertisement_id).update(
            is_premium=True,
            premium_until=self.expires_at,
        )
