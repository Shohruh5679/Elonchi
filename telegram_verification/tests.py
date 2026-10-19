import json

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone

from .models import TelegramVerificationToken


User = get_user_model()


@override_settings(BOT_API_SECRET="test-bot-api-secret-with-at-least-32-chars")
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
            HTTP_X_BOT_SECRET=settings.BOT_API_SECRET,
        )
        self.assertEqual(response.status_code, 200)
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.telegram_verified)

    def post_payload(self, data, **headers):
        return self.client.post(reverse("telegram_verification:bot_verify"),
            data=json.dumps(data), content_type="application/json", **headers)

    def test_site_secret_is_not_accepted_as_bot_secret(self):
        response = self.post_payload({}, HTTP_X_SITE_SECRET=settings.SECRET_KEY)
        self.assertEqual(response.status_code, 403)

    @override_settings(BOT_API_SECRET="")
    def test_unconfigured_bot_api_is_disabled(self):
        response = self.post_payload({})
        self.assertEqual(response.status_code, 403)

    def test_invalid_payload_shapes_return_400(self):
        for data in ([], None, "text", {"telegram_user_id": []}, {"telegram_user_id": True},
                     {"telegram_user_id": 123, "telegram_username": []},
                     {"telegram_user_id": 123, "token": {}}):
            response = self.post_payload(data, HTTP_X_BOT_SECRET=settings.BOT_API_SECRET)
            self.assertEqual(response.status_code, 400, data)
        response = self.client.post(reverse("telegram_verification:bot_verify"),
            data=b"\xff", content_type="application/json", HTTP_X_BOT_SECRET=settings.BOT_API_SECRET)
        self.assertEqual(response.status_code, 400)

    def test_token_cannot_be_replayed(self):
        user = User.objects.create_user(username="replay")
        token = TelegramVerificationToken.objects.create(user=user,
            expires_at=timezone.now() + timezone.timedelta(minutes=20))
        data = {"token": token.token, "telegram_user_id": 456}
        self.assertEqual(self.post_payload(data, HTTP_X_BOT_SECRET=settings.BOT_API_SECRET).status_code, 200)
        self.assertEqual(self.post_payload(data, HTTP_X_BOT_SECRET=settings.BOT_API_SECRET).status_code, 400)

    def test_telegram_account_cannot_verify_two_users(self):
        for index in range(2):
            user = User.objects.create_user(username=f"linked{index}")
            token = TelegramVerificationToken.objects.create(user=user,
                expires_at=timezone.now() + timezone.timedelta(minutes=20))
            response = self.post_payload({"token": token.token, "telegram_user_id": 789},
                HTTP_X_BOT_SECRET=settings.BOT_API_SECRET)
            self.assertEqual(response.status_code, 200 if index == 0 else 409)


@override_settings(BOT_API_SECRET="test-bot-api-secret-with-at-least-32-chars")
class TelegramConcurrencyTests(TransactionTestCase):
    def claim_together(self, token_values):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        barrier = Barrier(2)

        def claim(token):
            try:
                barrier.wait(timeout=10)
                return Client().post(reverse("telegram_verification:bot_verify"),
                    data=json.dumps({"token": token, "telegram_user_id": 123456}),
                    content_type="application/json", HTTP_X_BOT_SECRET=settings.BOT_API_SECRET).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return sorted(pool.map(claim, token_values))

    def token_for(self, username):
        user = User.objects.create_user(username=username)
        return TelegramVerificationToken.objects.create(user=user,
            expires_at=timezone.now() + timezone.timedelta(minutes=20))

    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_claims_use_a_token_once(self):
        token = self.token_for("same-token")
        self.assertEqual(self.claim_together([token.token, token.token]), [200, 400])
        self.assertEqual(TelegramVerificationToken.objects.filter(used_at__isnull=False).count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_claims_link_a_telegram_account_once(self):
        from accounts.models import Profile
        tokens = [self.token_for(f"claim-{index}").token for index in range(2)]
        self.assertEqual(self.claim_together(tokens), [200, 409])
        self.assertEqual(Profile.objects.filter(telegram_user_id=123456).count(), 1)
        self.assertEqual(TelegramVerificationToken.objects.filter(used_at__isnull=False).count(), 1)
