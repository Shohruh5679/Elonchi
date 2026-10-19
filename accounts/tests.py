from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.core.cache import cache
from django.core.management import call_command
from unittest.mock import patch
from io import StringIO
from django.urls import reverse


User = get_user_model()


class AccountTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_registration_creates_profile_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newuser",
                "phone": "+998901112233",
                "telegram": "ali",
                "password1": "StrongPass12345",
                "password2": "StrongPass12345",
                "terms": "on",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        user = User.objects.get(username="newuser")
        self.assertEqual(user.first_name, "")
        self.assertEqual(user.last_name, "")
        self.assertEqual(user.email, "")
        self.assertEqual(user.profile.phone, "+998901112233")
        self.assertEqual(user.profile.public_id, f"ELONCHI{user.id:06d}")
        self.assertFalse(user.profile.can_publish_ads)
        self.assertIn("_auth_user_id", self.client.session)

    def test_login_accepts_email(self):
        user = User.objects.create_user(
            username="emailuser",
            email="emailuser@example.com",
            password="StrongPass12345",
        )
        user.profile.phone = "+998901112244"
        user.profile.save()

        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "emailuser@example.com",
                "password": "StrongPass12345",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))

    def test_staff_login_redirects_to_admin_panel(self):
        User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="admin123321",
        )
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "admin",
                "password": "admin123321",
            },
        )
        self.assertRedirects(response, reverse("admin:index"))

    def test_profile_update(self):
        user = User.objects.create_user(username="editme", password="StrongPass12345")
        self.client.force_login(user)
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "first_name": "Edited",
                "last_name": "User",
                "email": "edited@example.com",
                "phone": "+998901112255",
                "telegram": "edited",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Edited")
        self.assertEqual(user.profile.phone, "+998901112255")

    @patch("django_ratelimit.core.time.time", return_value=1700000000)
    def test_login_rate_limit_returns_429(self, _clock):
        for _ in range(5):
            self.client.post(reverse("accounts:login"), {"username": "missing", "password": "bad"})
        response = self.client.post(reverse("accounts:login"), {"username": "missing", "password": "bad"})
        self.assertEqual(response.status_code, 429)

        self.assertEqual(response["Retry-After"], "60")

    def test_registration_requires_csrf(self):
        from django.test import Client
        response = Client(enforce_csrf_checks=True).post(reverse("accounts:register"), {})
        self.assertEqual(response.status_code, 403)

    def test_profile_change_revokes_telegram_verification(self):
        user = User.objects.create_user(username="verified", password="StrongPass12345")
        user.profile.telegram = "old_name"
        user.profile.telegram_verified = True
        user.profile.telegram_user_id = 123
        user.profile.save()
        self.client.force_login(user)
        response = self.client.post(reverse("accounts:profile_edit"), {
            "first_name": "User", "last_name": "Name", "email": "user@example.com",
            "phone": "+998901112266", "telegram": "new_name",
        })
        self.assertEqual(response.status_code, 302)
        user.profile.refresh_from_db()
        self.assertFalse(user.profile.telegram_verified)
        self.assertIsNone(user.profile.telegram_user_id)

    def test_ensure_admin_never_promotes_or_resets_existing_user(self):
        user = User.objects.create_user(username="existing", password="OriginalPass12345")
        with patch.dict("os.environ", {
            "DJANGO_SUPERUSER_USERNAME": user.username,
            "DJANGO_SUPERUSER_PASSWORD": "DifferentPass12345",
        }):
            call_command("ensure_admin", stdout=StringIO())
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password("OriginalPass12345"))

    def test_seed_data_refuses_production(self):
        from django.core.management.base import CommandError
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("seed_data", stdout=StringIO())

    def test_staff_without_profile_permission_cannot_grant_access(self):
        staff = User.objects.create_user(username="restricted_staff", is_staff=True)
        self.client.force_login(staff)
        response = self.client.post(reverse("admin:accounts_profile_grant_ad_access"), {
            "identifier": staff.profile.public_id,
        })
        self.assertEqual(response.status_code, 403)
        staff.profile.refresh_from_db()
        self.assertFalse(staff.profile.can_publish_ads)

    def test_unassigned_phone_does_not_collide_with_new_profile(self):
        first = User.objects.create_user(username="first")
        first.profile.phone = "+998000000002"
        first.profile.save()
        second = User.objects.create_user(username="second")
        self.assertIsNone(second.profile.phone)

    @patch("django_ratelimit.core.time.time", return_value=1700000000)
    def test_admin_login_cannot_bypass_rate_limit(self, _clock):
        for _ in range(5):
            self.client.post(reverse("admin:login"), {"username": "missing", "password": "bad"})
        response = self.client.post(reverse("admin:login"), {"username": "missing", "password": "bad"})
        self.assertEqual(response.status_code, 429)


class PublicIdMigrationTests(TestCase):
    def migrate_public_ids(self):
        from importlib import import_module
        from types import SimpleNamespace

        from django.apps import apps
        from django.db import connection, transaction

        migration = import_module("accounts.migrations.0007_elonchi_public_ids")
        with transaction.atomic():
            migration.normalize_public_ids(apps, SimpleNamespace(connection=connection))

    def test_existing_account_keeps_credentials_and_permissions(self):
        from .models import Profile

        user = User.objects.create_user(username="existing_member", password="OriginalPass12345")
        Profile.objects.filter(user=user).update(public_id="LEGACY000001", can_publish_ads=True)
        original_password = user.password
        self.migrate_public_ids()
        user.refresh_from_db()
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.public_id, f"ELONCHI{user.pk:06d}")
        self.assertTrue(user.profile.can_publish_ads)
        self.assertEqual(user.password, original_password)
        self.assertTrue(self.client.login(username="existing_member", password="OriginalPass12345"))

    def test_imported_ids_cannot_collide_and_rerun_is_stable(self):
        from .models import Profile

        first = User.objects.create_user(username="first_import")
        second = User.objects.create_user(username="second_import")
        Profile.objects.filter(user=first).update(public_id="LEGACY000001")
        Profile.objects.filter(user=second).update(public_id=f"ELONCHI{first.pk:06d}")
        Profile.objects.filter(user=first).update(public_id=f"ELONCHI{second.pk:06d}")
        for _ in range(2):
            self.migrate_public_ids()
            for user in (first, second):
                self.assertEqual(Profile.objects.get(user=user).public_id, f"ELONCHI{user.pk:06d}")
