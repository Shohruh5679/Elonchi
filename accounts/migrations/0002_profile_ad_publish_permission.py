from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def fill_public_ids(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    for profile in Profile.objects.order_by("id"):
        if not profile.public_id:
            profile.public_id = f"DM{profile.user_id:06d}"
            profile.save(update_fields=["public_id"])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="public_id",
            field=models.CharField(
                blank=True,
                db_index=True,
                max_length=16,
                null=True,
                unique=True,
                verbose_name="Foydalanuvchi ID",
            ),
        ),
        migrations.AddField(
            model_name="profile",
            name="can_publish_ads",
            field=models.BooleanField(
                db_index=True,
                default=False,
                verbose_name="Anketani hammaga ko'rsatish ruxsati",
            ),
        ),
        migrations.AddField(
            model_name="profile",
            name="publish_permission_granted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="profile",
            name="publish_permission_granted_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="granted_ad_publish_permissions",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(fill_public_ids, noop),
        migrations.AlterField(
            model_name="profile",
            name="public_id",
            field=models.CharField(
                blank=True,
                db_index=True,
                max_length=16,
                unique=True,
                verbose_name="Foydalanuvchi ID",
            ),
        ),
    ]
