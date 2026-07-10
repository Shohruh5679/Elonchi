from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from advertisements.models import Advertisement
from .models import Favorite, Like


def update_counter(advertisement_id, field, related_name):
    try:
        advertisement = Advertisement.objects.get(pk=advertisement_id)
    except Advertisement.DoesNotExist:
        return
    count = getattr(advertisement, related_name).count()
    Advertisement.objects.filter(pk=advertisement_id).update(**{field: count})


@receiver(post_save, sender=Like)
@receiver(post_delete, sender=Like)
def sync_like_count(sender, instance, **kwargs):
    update_counter(instance.advertisement_id, "likes_count", "likes")


@receiver(post_save, sender=Favorite)
@receiver(post_delete, sender=Favorite)
def sync_favorite_count(sender, instance, **kwargs):
    update_counter(instance.advertisement_id, "favorites_count", "favorites")
