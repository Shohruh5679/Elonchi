from django.db import migrations


DEFAULT_TARIFFS = [
    ("1 kunlik reklama", "1-day", 1, 100_000),
    ("3 kunlik reklama", "3-day", 3, 300_000),
    ("7 kunlik reklama", "7-day", 7, 700_000),
    ("15 kunlik reklama", "15-day", 15, 1_500_000),
    ("30 kunlik reklama", "30-day", 30, 3_000_000),
]


def create_default_tariffs(apps, schema_editor):
    PremiumPackage = apps.get_model("payments", "PremiumPackage")
    for name, code, days, price in DEFAULT_TARIFFS:
        PremiumPackage.objects.update_or_create(
            code=code,
            defaults={
                "name": name,
                "days": days,
                "price": price,
                "is_active": True,
            },
        )


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("payments", "0003_premiumorder_amount_paid_premiumorder_created_by_and_more"),
    ]

    operations = [
        migrations.RunPython(create_default_tariffs, noop),
    ]
