import json
import re

from django.conf import settings
from django.http import JsonResponse
from django.utils.crypto import constant_time_compare


def read_bot_payload(request):
    expected = settings.BOT_API_SECRET
    supplied = request.headers.get("X-Bot-Secret", "")
    if not expected or not constant_time_compare(supplied, expected):
        return None, JsonResponse({"ok": False, "error": "unauthorized"}, status=403)
    try:
        payload = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        payload = None
    if not isinstance(payload, dict):
        return None, JsonResponse({"ok": False, "error": "invalid_json"}, status=400)
    user_id = payload.get("telegram_user_id")
    username = payload.get("telegram_username", "")
    if (
        type(user_id) is not int or not 0 < user_id < 2**63
        or not isinstance(username, str)
        or (username and not re.fullmatch(r"[A-Za-z0-9_]{1,64}", username))
    ):
        return None, JsonResponse({"ok": False, "error": "invalid_telegram_user"}, status=400)
    return payload, None
