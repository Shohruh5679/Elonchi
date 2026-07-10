import uuid

from django.db import migrations, models


def fill_order_codes(apps, schema_editor):
    PremiumOrder = apps.get_model("payments", "PremiumOrder")
    for order in PremiumOrder.objects.filter(order_code__isnull=True):
        code = uuid.uuid4().hex[:12].upper()
        while PremiumOrder.objects.filter(order_code=code).exists():
            code = uuid.uuid4().hex[:12].upper()
        order.order_code = code
        order.save(update_fields=["order_code"])


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="premiumorder",
            name="order_code",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=24,
                null=True,
                unique=True,
            ),
        ),
        migrations.AddField(
            model_name="premiumorder",
            name="payment_note",
            field=models.CharField(blank=True, max_length=240),
        ),
        migrations.AddField(
            model_name="premiumorder",
            name="admin_note",
            field=models.CharField(blank=True, max_length=240),
        ),
        migrations.AddField(
            model_name="premiumorder",
            name="payment_confirmed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="premiumorder",
            name="provider",
            field=models.CharField(default="telegram", max_length=32),
        ),
        migrations.AlterField(
            model_name="premiumorder",
            name="status",
            field=models.CharField(
                choices=[
                    ("pending", "To'lov kutilmoqda"),
                    ("review", "Admin tekshiruvida"),
                    ("test", "Test rejim"),
                    ("paid", "To'langan"),
                    ("cancelled", "Bekor qilingan"),
                ],
                default="pending",
                max_length=16,
            ),
        ),
        migrations.RunPython(fill_order_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="premiumorder",
            name="order_code",
            field=models.CharField(editable=False, max_length=24, unique=True),
        ),
    ]
