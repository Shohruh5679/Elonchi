from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from advertisements.models import Advertisement, Category
from .models import Favorite, Like


User = get_user_model()


class InteractionTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Fitness", slug="fitness")
        self.user = User.objects.create_user(username="user", password="StrongPass12345")
        self.user.profile.can_publish_ads = True
        self.user.profile.save()
        self.ad = Advertisement.objects.create(
            owner=self.user,
            first_name="Ali",
            last_name="Valiyev",
            age=25,
            gender=Advertisement.Gender.MALE,
            height=180,
            weight=78,
            region="Toshkent",
            city="Chilonzor",
            phone="+998901110100",
            title="Fitness xizmat",
            short_description="Qisqa",
            description="Tavsif",
            category=self.category,
            hourly_price=100000,
            daily_price=700000,
            working_hours="10:00 - 20:00",
            available_days="Har kuni",
            location_text="Toshkent",
            contact_method=Advertisement.ContactMethod.BOTH,
            status=Advertisement.Status.APPROVED,
            published_at=timezone.now(),
        )

    def test_like_toggle(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("interactions:toggle_like", args=[self.ad.pk]))
        self.assertTrue(response.json()["active"])
        self.assertEqual(Like.objects.count(), 1)
        response = self.client.post(reverse("interactions:toggle_like", args=[self.ad.pk]))
        self.assertFalse(response.json()["active"])
        self.assertEqual(Like.objects.count(), 0)

    def test_favorite_toggle(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("interactions:toggle_favorite", args=[self.ad.pk]))
        self.assertTrue(response.json()["active"])
        self.assertEqual(Favorite.objects.count(), 1)
