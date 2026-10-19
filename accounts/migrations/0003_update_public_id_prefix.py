from django.db import migrations


def update_public_id_prefix(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    for profile in Profile.objects.filter(public_id__startswith="DM").iterator():
        suffix = profile.public_id[2:]
        if suffix.isdigit():
            profile.public_id = f"ELONCHI{suffix}"
            profile.save(update_fields=["public_id"])


def restore_public_id_prefix(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    for profile in Profile.objects.filter(public_id__startswith="ELONCHI").iterator():
        suffix = profile.public_id[len("ELONCHI"):]
        if suffix.isdigit():
            profile.public_id = f"DM{suffix}"
            profile.save(update_fields=["public_id"])


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_profile_ad_publish_permission"),
    ]

    operations = [
        migrations.RunPython(update_public_id_prefix, restore_public_id_prefix),
    ]
