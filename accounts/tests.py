from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class AccountTests(TestCase):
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
        self.assertEqual(user.profile.public_id, f"UZQIZLAR{user.id:06d}")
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
