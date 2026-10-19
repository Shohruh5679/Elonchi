from django.db import migrations


def rebrand_public_ids(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    for profile in Profile.objects.using(schema_editor.connection.alias).all().iterator():
        Profile.objects.using(schema_editor.connection.alias).filter(pk=profile.pk).update(
            public_id=f"BOZORJOY{profile.user_id:06d}"
        )


class Migration(migrations.Migration):
    dependencies = [("accounts", "0005_alter_profile_can_publish_ads_and_more")]
    operations = [migrations.RunPython(rebrand_public_ids)]
