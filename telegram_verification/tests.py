import json

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import TelegramVerificationToken


User = get_user_model()


class TelegramVerificationTests(TestCase):
    def test_bot_verifies_user(self):
        user = User.objects.create_user(username="telegram", password="StrongPass12345")
        token = TelegramVerificationToken.objects.create(
            user=user,
            expires_at=timezone.now() + timezone.timedelta(minutes=20),
        )
        response = self.client.post(
            reverse("telegram_verification:bot_verify"),
            data=json.dumps(
                {
                    "token": token.token,
                    "telegram_user_id": 123,
                    "telegram_username": "telegram_user",
                }
            ),
            content_type="application/json",
            HTTP_X_SITE_SECRET=settings.SECRET_KEY,
        )
        self.assertEqual(response.status_code, 200)
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.telegram_verified)
