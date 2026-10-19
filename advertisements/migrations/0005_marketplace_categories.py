from django.db import migrations


def switch_to_marketplace(apps, schema_editor):
    alias = schema_editor.connection.alias
    Advertisement = apps.get_model("advertisements", "Advertisement")
    Category = apps.get_model("advertisements", "Category")
    # Existing records belong to the retired product. Keep an admin archive,
    # but never republish their descriptions or photos in the new marketplace.
    Advertisement.objects.using(alias).update(status="archived", is_premium=False, premium_until=None)
    Category.objects.using(alias).update(is_active=False)
    categories = [
        ("uy-joy", "Uy-joy", "property"), ("transport", "Transport", "vehicle"),
        ("elektronika", "Elektronika", "general"), ("ish", "Ish o'rinlari", "job"),
        ("xizmatlar", "Xizmatlar", "service"), ("uy-va-bog", "Uy va bog'", "general"),
        ("kiyim", "Kiyim va aksessuarlar", "general"), ("bolalar", "Bolalar uchun", "general"),
        ("sport", "Sport va hordiq", "general"), ("hayvonlar", "Hayvonlar", "general"),
        ("biznes", "Biznes va uskunalar", "general"), ("boshqa", "Boshqa e'lonlar", "general"),
    ]
    for index, (slug, name, kind) in enumerate(categories):
        # Reserve canonical names without making a retired category active again.
        Category.objects.using(alias).filter(slug=slug).update(slug=f"legacy-{slug}")
        Category.objects.using(alias).filter(name=name).update(name=f"Arxiv: {name}")
        Category.objects.using(alias).create(name=name, slug=slug, kind=kind, sort_order=index, is_active=True)


class Migration(migrations.Migration):
    dependencies = [("advertisements", "0004_alter_category_options_remove_advertisement_age_and_more")]
    operations = [migrations.RunPython(switch_to_marketplace)]
