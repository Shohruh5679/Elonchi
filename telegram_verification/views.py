
from django.conf import settings
from django.contrib import messages
from django.db import transaction, IntegrityError
from accounts.models import Profile
from django.views.decorators.cache import never_cache
from django_ratelimit.decorators import ratelimit
from core.bot_api import read_bot_payload
from advertisements.models import normalize_telegram_username
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import TelegramVerificationToken


@login_required
@never_cache
@ratelimit(key="user", rate="10/h", block=True)
def create_token(request):
    token = TelegramVerificationToken.objects.filter(
        user=request.user, used_at__isnull=True, expires_at__gt=timezone.now()
    ).first()
    if token is None:
        token = TelegramVerificationToken.objects.create(
            user=request.user,
            expires_at=timezone.now() + timezone.timedelta(minutes=20),
        )
    bot_link = ""
    username = normalize_telegram_username(settings.TELEGRAM_BOT_USERNAME)
    if username:
        bot_link = f"https://t.me/{username}?start={token.token}"
    messages.info(request, "Telegram tasdiqlash tokeni 20 daqiqa amal qiladi.")
    return render(
        request,
        "telegram_verification/verify.html",
        {"verification_token": token, "bot_link": bot_link},
    )


@csrf_exempt
@require_POST
@transaction.atomic
def bot_verify(request):
    payload, error = read_bot_payload(request)
    if error is not None:
        return error

    token_value = payload.get("token")
    telegram_user_id = payload.get("telegram_user_id")
    telegram_username = payload.get("telegram_username", "")
    if not isinstance(token_value, str) or not 1 <= len(token_value) <= 96:
        return JsonResponse({"ok": False, "error": "invalid_token"}, status=400)
    try:
        token = TelegramVerificationToken.objects.select_for_update().get(
            token=token_value
        )
    except TelegramVerificationToken.DoesNotExist:
        return JsonResponse({"ok": False, "error": "token_not_found"}, status=404)

    if not token.is_valid:
        return JsonResponse({"ok": False, "error": "token_expired_or_used"}, status=400)

    profile = Profile.objects.select_for_update().get(user_id=token.user_id)
    profile.telegram_verified = True
    profile.telegram_user_id = telegram_user_id
    profile.telegram = telegram_username
    try:
        with transaction.atomic():
            profile.save(update_fields=["telegram_verified", "telegram_user_id", "telegram", "updated_at"])
    except IntegrityError:
        return JsonResponse({"ok": False, "error": "telegram_already_linked"}, status=409)
    token.mark_used(telegram_user_id=telegram_user_id, telegram_username=telegram_username)
    return JsonResponse({"ok": True, "username": token.user.username})
