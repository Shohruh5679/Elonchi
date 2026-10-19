import logging

from django.db import transaction
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


def delete_after_commit(instance, field, name):
    if not name:
        return
    storage = instance._meta.get_field(field).storage
    model = type(instance)

    def cleanup():
        # A legacy file may be referenced by another row.
        if not model.objects.filter(**{field: name}).exists():
            try:
                storage.delete(name)
            except OSError:
                logger.exception("Could not remove an obsolete uploaded file")

    transaction.on_commit(cleanup)


@receiver(post_delete, sender="advertisements.AdvertisementImage")
def delete_ad_image_file(sender, instance, **kwargs):
    delete_after_commit(instance, "image", instance.image.name)


@receiver(post_delete, sender="accounts.Profile")
def delete_avatar_file(sender, instance, **kwargs):
    delete_after_commit(instance, "avatar", instance.avatar.name)


@receiver(pre_save, sender="advertisements.AdvertisementImage")
@receiver(pre_save, sender="accounts.Profile")
def delete_replaced_upload(sender, instance, **kwargs):
    if not instance.pk:
        return
    field = "avatar" if sender._meta.label_lower == "accounts.profile" else "image"
    old = sender.objects.filter(pk=instance.pk).values_list(field, flat=True).first()
    current = getattr(instance, field)
    if old and old != current.name:
        delete_after_commit(instance, field, old)
