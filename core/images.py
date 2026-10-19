from io import BytesIO
import uuid
import warnings

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError


def validate_image(image):
    if image.size > settings.MAX_UPLOAD_SIZE:
        raise ValidationError("Rasm hajmi 5MB dan oshmasin.")
    try:
        image.seek(0)
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(image) as opened:
                if opened.format not in {"JPEG", "PNG", "WEBP"}:
                    raise ValidationError("Faqat JPG, PNG yoki WEBP rasm yuklang.")
                if opened.width * opened.height > settings.MAX_IMAGE_PIXELS:
                    raise ValidationError("Rasm o'lchami juda katta.")
                opened.verify()
            image.seek(0)
            with Image.open(image) as opened:
                opened.load()
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ValidationError("Yaroqli JPG, PNG yoki WEBP rasm yuklang.") from exc
    finally:
        image.seek(0)


def sanitize_image(image):
    """Decode and re-encode uploads, dropping metadata and trailing active content."""
    validate_image(image)
    try:
        with Image.open(image) as opened:
            clean = ImageOps.exif_transpose(opened).convert("RGB")
            clean.thumbnail((2400, 2400))
            output = BytesIO()
            clean.save(output, format="JPEG", quality=88)
    except (OSError, ValueError) as exc:
        raise ValidationError("Rasmni o'qib bo'lmadi.") from exc
    finally:
        image.seek(0)
    return ContentFile(output.getvalue(), name=f"{uuid.uuid4().hex}.jpg")
