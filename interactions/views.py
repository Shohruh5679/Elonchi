from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from advertisements.models import Advertisement
from .models import Favorite, Like


def auth_required_json(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"ok": False, "login_required": True, "login_url": "/accounts/login/"},
            status=401,
        )
    return None


@require_POST
@transaction.atomic
def toggle_like(request, pk):
    auth_response = auth_required_json(request)
    if auth_response:
        return auth_response
    ad = get_object_or_404(Advertisement.objects.public().select_for_update(), pk=pk)
    like, created = Like.objects.get_or_create(user=request.user, advertisement=ad)
    active = created
    if not created:
        like.delete()
        active = False
    likes_count = ad.likes.count()
    Advertisement.objects.filter(pk=ad.pk).update(likes_count=likes_count)
    return JsonResponse({"ok": True, "active": active, "count": likes_count})


@require_POST
@transaction.atomic
def toggle_favorite(request, pk):
    auth_response = auth_required_json(request)
    if auth_response:
        return auth_response
    ad = get_object_or_404(Advertisement.objects.public().select_for_update(), pk=pk)
    favorite, created = Favorite.objects.get_or_create(user=request.user, advertisement=ad)
    active = created
    if not created:
        favorite.delete()
        active = False
    favorites_count = ad.favorites.count()
    Advertisement.objects.filter(pk=ad.pk).update(favorites_count=favorites_count)
    return JsonResponse({"ok": True, "active": active, "count": favorites_count})
