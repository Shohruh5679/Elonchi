import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import TelegramVerificationToken


@login_required
def create_token(request):
    token = TelegramVerificationToken.objects.create(
        user=request.user,
        expires_at=timezone.now() + timezone.timedelta(minutes=20),
    )
    bot_link = ""
    if request.GET.get("bot"):
        bot_link = f"https://t.me/{request.GET['bot']}?start={token.token}"
    messages.info(request, "Telegram tasdiqlash tokeni 20 daqiqa amal qiladi.")
    return render(
        request,
        "telegram_verification/verify.html",
        {"verification_token": token, "bot_link": bot_link},
    )


@csrf_exempt
@require_POST
def bot_verify(request):
    secret = request.headers.get("X-Site-Secret", "")
    if secret != settings.SECRET_KEY:
        return JsonResponse({"ok": False, "error": "unauthorized"}, status=403)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "invalid_json"}, status=400)

    token_value = payload.get("token")
    telegram_user_id = payload.get("telegram_user_id")
    telegram_username = payload.get("telegram_username", "")
    try:
        token = TelegramVerificationToken.objects.select_related("user__profile").get(
            token=token_value
        )
    except TelegramVerificationToken.DoesNotExist:
        return JsonResponse({"ok": False, "error": "token_not_found"}, status=404)

    if not token.is_valid:
        return JsonResponse({"ok": False, "error": "token_expired_or_used"}, status=400)

    token.mark_used(telegram_user_id=telegram_user_id, telegram_username=telegram_username)
    profile = token.user.profile
    profile.telegram_verified = True
    if telegram_username:
        profile.telegram = telegram_username
    profile.save(update_fields=["telegram_verified", "telegram", "updated_at"])
    return JsonResponse({"ok": True, "username": token.user.username})
