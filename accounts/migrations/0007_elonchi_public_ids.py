from uuid import uuid4

from django.db import migrations


def normalize_public_ids(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    profiles = Profile.objects.using(schema_editor.connection.alias)
    # Free the unique namespace before assigning canonical IDs. This also
    # handles an imported profile holding another user's future public ID.
    for pk in profiles.values_list("pk", flat=True).iterator():
        temporary_id = f"tmp-{uuid4().hex[:20]}"
        while profiles.filter(public_id=temporary_id).exists():
            temporary_id = f"tmp-{uuid4().hex[:20]}"
        profiles.filter(pk=pk).update(public_id=temporary_id)
    for pk, user_id in profiles.values_list("pk", "user_id").iterator():
        profiles.filter(pk=pk).update(public_id=f"ELONCHI{user_id:06d}")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0006_marketplace_public_ids")]
    operations = [migrations.RunPython(normalize_public_ids)]
