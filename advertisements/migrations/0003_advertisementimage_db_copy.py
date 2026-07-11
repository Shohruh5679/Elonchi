import mimetypes
from pathlib import Path

from django.db import migrations, models


def backfill_image_data(apps, schema_editor):
    AdvertisementImage = apps.get_model("advertisements", "AdvertisementImage")
    images = AdvertisementImage.objects.exclude(image="").filter(image_data__isnull=True)
    for image in images.iterator():
        try:
            with image.image.open("rb") as file_obj:
                data = file_obj.read()
        except (FileNotFoundError, OSError, ValueError):
            continue
        if not data:
            continue
        image.image_data = data
        image.image_filename = Path(image.image.name).name
        image.image_content_type = (
            mimetypes.guess_type(image.image.name)[0] or "application/octet-stream"
        )
        image.save(update_fields=["image_data", "image_filename", "image_content_type"])


class Migration(migrations.Migration):
    dependencies = [
        ("advertisements", "0002_advertisement_bust_size_advertisement_night_price_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="advertisementimage",
            name="image_data",
            field=models.BinaryField(blank=True, editable=False, null=True),
        ),
        migrations.AddField(
            model_name="advertisementimage",
            name="image_content_type",
            field=models.CharField(blank=True, editable=False, max_length=120),
        ),
        migrations.AddField(
            model_name="advertisementimage",
            name="image_filename",
            field=models.CharField(blank=True, editable=False, max_length=255),
        ),
        migrations.RunPython(backfill_image_data, migrations.RunPython.noop),
    ]
