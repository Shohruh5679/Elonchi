import mimetypes
import re
from pathlib import Path
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from accounts.validators import validate_uz_phone
from core.images import sanitize_image, validate_image


TELEGRAM_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
TELEGRAM_HOSTS = {"t.me", "telegram.me", "www.t.me", "www.telegram.me"}


def normalize_telegram_username(value):
    value = (value or "").strip()
    if not value:
        return ""

    if value.startswith(("https://", "http://")):
        parsed = urlparse(value)
        if parsed.netloc.lower() not in TELEGRAM_HOSTS:
            return ""
        value = parsed.path.strip("/").split("/", 1)[0]
    elif value.lower().startswith(("t.me/", "telegram.me/")):
        value = value.split("/", 1)[1]

    username = value.strip().lstrip("@").split("?", 1)[0].strip("/")
    if not TELEGRAM_USERNAME_RE.fullmatch(username):
        return ""
    return username


class Category(models.Model):
    class Kind(models.TextChoices):
        GENERAL = "general", "Mahsulotlar"
        PROPERTY = "property", "Ko'chmas mulk"
        VEHICLE = "vehicle", "Transport"
        JOB = "job", "Ish o'rinlari"
        SERVICE = "service", "Xizmatlar"

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.GENERAL)
    sort_order = models.PositiveSmallIntegerField(default=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    @property
    def icon_name(self):
        return {"uy-joy": "home", "transport": "car", "elektronika": "device",
                "ish": "briefcase", "xizmatlar": "tool", "uy-va-bog": "sofa",
                "kiyim": "shirt", "bolalar": "gift", "sport": "bike",
                "hayvonlar": "paw", "biznes": "store"}.get(self.slug, "grid")


class AdvertisementQuerySet(models.QuerySet):
    def approved(self):
        return self.filter(status=Advertisement.Status.APPROVED)

    def public(self):
        return self.approved().filter(owner__profile__can_publish_ads=True, category__is_active=True)

    def visible(self):
        return (
            self.public()
            .select_related("owner", "owner__profile", "category")
            .prefetch_related("images")
        )

    def premium_first(self):
        now = timezone.now()
        return self.order_by(
            models.Case(
                models.When(is_premium=True, premium_until__gt=now, then=0),
                default=1,
                output_field=models.IntegerField(),
            ),
            "-published_at",
            "-created_at",
        )


class Advertisement(models.Model):
    class ListingType(models.TextChoices):
        SALE = "sale", "Sotiladi"
        RENT = "rent", "Ijaraga beriladi"
        SERVICE = "service", "Xizmat taklifi"
        JOB = "job", "Ish taklifi"
        WANTED = "wanted", "Qidiryapman"

    class Currency(models.TextChoices):
        UZS = "UZS", "so'm"
        USD = "USD", "AQSH dollari"

    class PriceUnit(models.TextChoices):
        TOTAL = "total", "Jami"
        MONTH = "month", "Oyiga"
        DAY = "day", "Kuniga"
        HOUR = "hour", "Soatiga"

    class Condition(models.TextChoices):
        NEW = "new", "Yangi"
        USED = "used", "Ishlatilgan"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Moderatsiyada"
        APPROVED = "approved", "Tasdiqlangan"
        REJECTED = "rejected", "Rad etilgan"
        BLOCKED = "blocked", "Bloklangan"
        ARCHIVED = "archived", "Arxivlangan"

    class ContactMethod(models.TextChoices):
        PHONE = "phone", "Telefon"
        TELEGRAM = "telegram", "Telegram"
        BOTH = "both", "Telefon va Telegram"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="advertisements",
    )
    contact_name = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=120)
    city = models.CharField(max_length=120)
    phone = models.CharField(max_length=13, validators=[validate_uz_phone])
    telegram = models.CharField(max_length=64, blank=True)
    title = models.CharField(max_length=160)
    short_description = models.CharField(max_length=240)
    description = models.TextField()
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="advertisements",
    )
    listing_type = models.CharField(max_length=16, choices=ListingType.choices, default=ListingType.SALE)
    price = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True,
                               validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.UZS)
    price_unit = models.CharField(max_length=8, choices=PriceUnit.choices, default=PriceUnit.TOTAL)
    negotiable = models.BooleanField(default=False)
    condition = models.CharField(max_length=8, choices=Condition.choices, blank=True)
    property_area = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True,
                                       validators=[MinValueValidator(1)])
    rooms = models.PositiveSmallIntegerField(blank=True, null=True, validators=[MinValueValidator(1), MaxValueValidator(100)])
    vehicle_make = models.CharField(max_length=80, blank=True)
    vehicle_model = models.CharField(max_length=80, blank=True)
    vehicle_year = models.PositiveSmallIntegerField(blank=True, null=True, validators=[MinValueValidator(1900)])
    mileage = models.PositiveIntegerField(blank=True, null=True)
    contact_method = models.CharField(
        max_length=16,
        choices=ContactMethod.choices,
        default=ContactMethod.PHONE,
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    rejection_reason = models.TextField(blank=True)
    is_premium = models.BooleanField(default=False)
    premium_until = models.DateTimeField(blank=True, null=True)
    views_count = models.PositiveIntegerField(default=0)
    likes_count = models.PositiveIntegerField(default=0)
    favorites_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)

    objects = AdvertisementQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["is_premium", "premium_until"]),
            models.Index(fields=["region", "city"]),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("advertisements:detail", kwargs={"pk": self.pk})

    def clean(self):
        super().clean()
        errors = {}
        if self.price is None and not self.negotiable:
            errors["price"] = "Narx kiriting yoki 'Narx kelishiladi'ni belgilang."
        if self.vehicle_year and self.vehicle_year > timezone.localdate().year + 1:
            errors["vehicle_year"] = "Ishlab chiqarilgan yilni to'g'ri kiriting."
        if self.contact_method in {self.ContactMethod.TELEGRAM, self.ContactMethod.BOTH} and not self.telegram_username:
            errors["telegram"] = "Telegram username kiriting yoki telefon orqali aloqani tanlang."
        if errors:
            raise ValidationError(errors)

    @property
    def currency_label(self):
        return "$" if self.currency == self.Currency.USD else "so'm"

    @property
    def price_suffix(self):
        return {"month": "/ oy", "day": "/ kun", "hour": "/ soat"}.get(self.price_unit, "")

    @property
    def telegram_username(self):
        return normalize_telegram_username(self.telegram)

    @property
    def telegram_url(self):
        username = self.telegram_username
        if not username:
            return ""
        return f"https://telegram.me/{username}"

    @property
    def premium_active(self):
        return bool(self.is_premium and self.premium_until and self.premium_until > timezone.now())

    @property
    def main_image(self):
        prefetched_images = getattr(self, "_prefetched_objects_cache", {}).get("images")
        if prefetched_images is not None:
            return next(
                (image for image in prefetched_images if image.is_main),
                prefetched_images[0] if prefetched_images else None,
            )
        return self.images.filter(is_main=True).first() or self.images.first()

    @property
    def owner_verified(self):
        profile = getattr(self.owner, "profile", None)
        return bool(profile and profile.telegram_verified)

    def approve(self, admin_user=None):
        self.status = self.Status.APPROVED
        if not self.published_at:
            self.published_at = timezone.now()
        self.save(update_fields=["status", "published_at", "updated_at"])
        profile = getattr(self.owner, "profile", None)
        if profile and not profile.can_publish_ads:
            profile.grant_ad_publish_permission(admin_user)


def validate_ad_image(image):
    validate_image(image)


class AdvertisementImageManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().defer("image_data")


class AdvertisementImage(models.Model):
    objects = AdvertisementImageManager()
    advertisement = models.ForeignKey(
        Advertisement,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to="advertisement_images/%Y/%m/")
    image_data = models.BinaryField(blank=True, null=True, editable=False)
    image_content_type = models.CharField(max_length=120, blank=True, editable=False)
    image_filename = models.CharField(max_length=255, blank=True, editable=False)
    is_main = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.advertisement_id} image {self.pk}"

    @property
    def display_url(self):
        if self.pk:
            return reverse("advertisements:image_file", kwargs={"pk": self.pk})
        if self.image:
            return self.image.url
        return ""

    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            self.image = sanitize_image(self.image)
            self.image_data = None
            self.cache_image_data()
        super().save(*args, **kwargs)

    def cache_image_data(self):
        if not self.image:
            return
        current_filename = Path(self.image.name).name
        if self.image_data and self.image_filename == current_filename:
            return
        try:
            file_obj = self.image.file
        except ValueError:
            return

        position = None
        try:
            position = file_obj.tell()
        except (AttributeError, OSError):
            pass
        try:
            file_obj.seek(0)
        except (AttributeError, OSError):
            pass

        if hasattr(file_obj, "chunks"):
            data = b"".join(file_obj.chunks())
        else:
            data = file_obj.read()

        if position is not None:
            try:
                file_obj.seek(position)
            except (AttributeError, OSError):
                pass

        if data:
            self.image_data = data
            self.image_filename = current_filename
            self.image_content_type = (
                getattr(file_obj, "content_type", "")
                or mimetypes.guess_type(self.image.name)[0]
                or "application/octet-stream"
            )

    def clean(self):
        super().clean()
        if self.image:
            validate_ad_image(self.image)


class Report(models.Model):
    class Reason(models.TextChoices):
        WRONG_INFO = "wrong_info", "Noto'g'ri ma'lumot"
        FAKE = "fake", "Soxta e'lon"
        SPAM = "spam", "Spam"
        OFFENSIVE = "offensive", "Haqoratli kontent"
        COPYRIGHT = "copyright", "Mualliflik huquqi buzilishi"
        OTHER = "other", "Boshqa"

    advertisement = models.ForeignKey(
        Advertisement,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="reports",
    )
    reason = models.CharField(max_length=32, choices=Reason.choices)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_reason_display()} - {self.advertisement_id}"
