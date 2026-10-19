from django.contrib.auth import get_user_model
from django.conf import settings
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
import json

from advertisements.models import Advertisement, Category
from .models import PremiumOrder, PremiumPackage


User = get_user_model()


@override_settings(BOT_API_SECRET="test-bot-api-secret-with-at-least-32-chars")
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
        admin.user_permissions.add(*Permission.objects.filter(codename__in=["add_premiumorder", "change_premiumorder"]))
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

    def test_invalid_payment_keeps_form_errors_and_package_context(self):
        admin = User.objects.create_user(username="payment-form-admin", is_staff=True, is_superuser=True)
        self.client.force_login(admin)
        response = self.client.post(reverse("payments:activate"), {"amount_paid": "-1"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertTrue(response.context["is_payment_admin"])
        self.assertTrue(response.context["packages"].exists())
        self.assertContains(response, "errorlist")
        self.assertContains(response, "To'lovni saqlash")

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
            HTTP_X_BOT_SECRET=settings.BOT_API_SECRET,
        )
        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, PremiumOrder.Status.REVIEW)

    def test_default_tariffs_are_created(self):
        one_day = PremiumPackage.objects.get(code="1-day")
        thirty_days = PremiumPackage.objects.get(code="30-day")
        self.assertEqual(one_day.price, 100000)
        self.assertEqual(thirty_days.price, 3000000)

    def test_activation_is_idempotent_and_preserves_expiry(self):
        user, ad = self.make_ad()
        package = PremiumPackage.objects.get(code="3-day")
        order = PremiumOrder.objects.create(user=user, advertisement=ad, package=package)
        stale = PremiumOrder.objects.get(pk=order.pk)
        order.activate()
        expires = order.expires_at
        stale.activate()
        ad.refresh_from_db()
        self.assertEqual(stale.expires_at, expires)
        self.assertEqual(ad.premium_until, expires)

    def test_new_order_extends_existing_premium(self):
        user, ad = self.make_ad()
        package = PremiumPackage.objects.get(code="3-day")
        first = PremiumOrder.objects.create(user=user, advertisement=ad, package=package)
        second = PremiumOrder.objects.create(user=user, advertisement=ad, package=package)
        first.activate()
        second.activate()
        self.assertEqual(second.expires_at, first.expires_at + timezone.timedelta(days=3))

    def test_cancelled_order_cannot_activate(self):
        user, ad = self.make_ad()
        order = PremiumOrder.objects.create(user=user, advertisement=ad,
            package=PremiumPackage.objects.get(code="1-day"), status=PremiumOrder.Status.CANCELLED)
        order.activate()
        ad.refresh_from_db()
        self.assertFalse(ad.is_premium)
        self.assertEqual(order.status, PremiumOrder.Status.CANCELLED)

    def test_staff_requires_payment_permissions(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(reverse("payments:activate"), {}).status_code, 403)

    def test_order_is_private_to_its_owner(self):
        user, ad = self.make_ad()
        order = PremiumOrder.objects.create(user=user, advertisement=ad,
            package=PremiumPackage.objects.get(code="1-day"))
        other = User.objects.create_user(username="other")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("payments:order_detail", args=[order.order_code])).status_code, 404)

    def test_review_cannot_reopen_closed_order(self):
        user, ad = self.make_ad()
        order = PremiumOrder.objects.create(user=user, advertisement=ad,
            package=PremiumPackage.objects.get(code="1-day"), status=PremiumOrder.Status.CANCELLED)
        order.mark_review(telegram_user_id=123)
        self.assertEqual(order.status, PremiumOrder.Status.CANCELLED)

    def test_invalid_payment_payload_returns_400(self):
        for payload in ([], {"telegram_user_id": 123, "order_code": []}):
            response = self.client.post(reverse("payments:telegram_payment"), data=json.dumps(payload),
                content_type="application/json", HTTP_X_BOT_SECRET=settings.BOT_API_SECRET)
            self.assertEqual(response.status_code, 400)


from django.test import TransactionTestCase, skipUnlessDBFeature


class PremiumConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_orders_preserve_both_premium_periods(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        user, ad = PremiumTests.make_ad(self)
        package = PremiumPackage.objects.create(name="Concurrent orders", code="concurrent-orders", days=3, price=300000)
        orders = [PremiumOrder.objects.create(user=user, advertisement=ad, package=package) for _ in range(2)]
        barrier = Barrier(2)

        def activate(order_id):
            try:
                order = PremiumOrder.objects.get(pk=order_id)
                barrier.wait(timeout=10)
                order.activate()
                return order.expires_at
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            expiry = sorted(pool.map(activate, [order.pk for order in orders]))
        ad.refresh_from_db()
        self.assertEqual(expiry[1], expiry[0] + timezone.timedelta(days=3))
        self.assertEqual(ad.premium_until, expiry[1])

    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_activation_of_same_order_is_idempotent(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        user, ad = PremiumTests.make_ad(self)
        package = PremiumPackage.objects.create(name="Concurrency", code="concurrency", days=3, price=300000)
        order = PremiumOrder.objects.create(user=user, advertisement=ad, package=package)
        barrier = Barrier(2)

        def activate():
            try:
                stale = PremiumOrder.objects.get(pk=order.pk)
                barrier.wait(timeout=10)
                stale.activate()
                return stale.expires_at
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: activate(), range(2)))
        ad.refresh_from_db()
        self.assertEqual(results[0], results[1])
        self.assertEqual(ad.premium_until, results[0])
