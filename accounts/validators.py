import re

from django.core.exceptions import ValidationError


UZ_PHONE_RE = re.compile(r"^\+998\d{9}$")


def validate_uz_phone(value):
    if value and not UZ_PHONE_RE.match(value):
        raise ValidationError("Telefon +998XXXXXXXXX formatida bo'lishi kerak.")
