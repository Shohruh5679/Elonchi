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
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class AdvertisementQuerySet(models.QuerySet):
    def approved(self):
        return self.filter(status=Advertisement.Status.APPROVED)

    def public(self):
        return self.approved().filter(owner__profile__can_publish_ads=True)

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
    class Gender(models.TextChoices):
        FEMALE = "female", "Ayol"
        MALE = "male", "Erkak"
        OTHER = "other", "Boshqa"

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
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    age = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(18), MaxValueValidator(100)],
        blank=True,
        null=True,
    )
    birth_date = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=16, choices=Gender.choices)
    height = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(100), MaxValueValidator(230)]
    )
    weight = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(35), MaxValueValidator(220)]
    )
    bust_size = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        blank=True,
        null=True,
        help_text="Masalan: 2.5",
    )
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
    hourly_price = models.PositiveIntegerField(blank=True, null=True)
    daily_price = models.PositiveIntegerField(blank=True, null=True)
    night_price = models.PositiveIntegerField(blank=True, null=True)
    negotiable = models.BooleanField(default=False)
    service_at_my_place = models.BooleanField(default=True)
    service_outcall = models.BooleanField(default=True)
    working_hours = models.CharField(max_length=120)
    available_days = models.CharField(max_length=180)
    location_text = models.CharField(max_length=240)
    contact_method = models.CharField(
        max_length=16,
        choices=ContactMethod.choices,
        default=ContactMethod.BOTH,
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
    max_size = getattr(settings, "MAX_UPLOAD_SIZE", 5 * 1024 * 1024)
    if image.size > max_size:
        raise ValidationError("Rasm hajmi 5MB dan oshmasin.")
    content_type = getattr(image, "content_type", "")
    allowed = getattr(settings, "ALLOWED_IMAGE_CONTENT_TYPES", set())
    if content_type and content_type not in allowed:
        raise ValidationError("Faqat JPG, PNG yoki WEBP rasm yuklang.")


class AdvertisementImage(models.Model):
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
        if self.pk and self.image_data:
            return reverse("advertisements:image_file", kwargs={"pk": self.pk})
        if self.image:
            return self.image.url
        return ""

    def save(self, *args, **kwargs):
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
        FAKE = "fake", "Soxta profil"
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
