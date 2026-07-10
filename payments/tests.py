from django.contrib.auth import get_user_model
from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
import json

from advertisements.models import Advertisement, Category
from .models import PremiumOrder, PremiumPackage


User = get_user_model()


class PremiumTests(TestCase):
    def make_ad(self):
        user = User.objects.create_user(username="premium", password="StrongPass12345")
        category = Category.objects.create(name="Event", slug="event")
        ad = Advertisement.objects.create(
            owner=user,
            first_name="Ali",
            last_name="Valiyev",
            age=25,
            gender=Advertisement.Gender.MALE,
            height=180,
            weight=78,
            region="Toshkent",
            city="Chilonzor",
            phone="+998901110200",
            title="Event xizmat",
            short_description="Qisqa",
            description="Tavsif",
            category=category,
            hourly_price=100000,
            daily_price=700000,
            working_hours="10:00 - 20:00",
            available_days="Har kuni",
            location_text="Toshkent",
            contact_method=Advertisement.ContactMethod.BOTH,
            status=Advertisement.Status.APPROVED,
            published_at=timezone.now(),
        )
        return user, ad

    def test_user_cannot_create_premium_order(self):
        user, ad = self.make_ad()
        package = PremiumPackage.objects.get(code="1-day")
        self.client.force_login(user)
        response = self.client.post(
            reverse("payments:activate"),
            {"advertisement": ad.pk, "package": package.pk, "payment_note": "telegram"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(PremiumOrder.objects.filter(user=user, advertisement=ad).exists())

    def test_admin_creates_payment_and_activates_premium(self):
        user, ad = self.make_ad()
        admin = User.objects.create_user(
            username="payment_admin",
            password="StrongPass12345",
            is_staff=True,
        )
        package = PremiumPackage.objects.get(code="1-day")
        self.client.force_login(admin)
        response = self.client.post(
            reverse("payments:activate"),
            {
                "advertisement": ad.pk,
                "package": package.pk,
                "payment_method": PremiumOrder.PaymentMethod.ADMIN_MANUAL,
                "amount_paid": 100000,
                "payment_note": "admin qabul qildi",
                "admin_note": "manual",
                "activate_now": "on",
            },
        )
        order = PremiumOrder.objects.get(user=user, advertisement=ad)
        self.assertRedirects(
            response,
            reverse("payments:order_detail", args=[order.order_code]),
        )
        ad.refresh_from_db()
        self.assertEqual(order.created_by, admin)
        self.assertEqual(order.status, PremiumOrder.Status.PAID)
        self.assertEqual(order.amount_paid, 100000)
        self.assertTrue(ad.premium_active)

    def test_telegram_payment_endpoint_marks_review(self):
        user, ad = self.make_ad()
        package = PremiumPackage.objects.get(code="3-day")
        order = PremiumOrder.objects.create(user=user, advertisement=ad, package=package)
        response = self.client.post(
            reverse("payments:telegram_payment"),
            data=json.dumps(
                {
                    "order_code": order.order_code,
                    "telegram_user_id": 123,
                    "telegram_username": "buyer",
                }
            ),
            content_type="application/json",
            HTTP_X_SITE_SECRET=settings.SECRET_KEY,
        )
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, PremiumOrder.Status.REVIEW)

    def test_default_tariffs_are_created(self):
        one_day = PremiumPackage.objects.get(code="1-day")
        thirty_days = PremiumPackage.objects.get(code="30-day")
        self.assertEqual(one_day.price, 100000)
        self.assertEqual(thirty_days.price, 3000000)
