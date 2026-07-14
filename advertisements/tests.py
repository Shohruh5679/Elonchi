from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from .models import Advertisement, AdvertisementImage, Category


User = get_user_model()


def upload_image(name="test.jpg"):
    return SimpleUploadedFile(name, b"image-bytes", content_type="image/jpeg")


class AdvertisementTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Ta'lim", slug="talim")
        self.user = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="StrongPass12345",
        )
        self.user.profile.phone = "+998901110000"
        self.user.profile.can_publish_ads = True
        self.user.profile.save()
        self.other = User.objects.create_user(username="other", password="StrongPass12345")

    def ad_payload(self):
        return {
            "first_name": "Ali",
            "last_name": "Valiyev",
            "age": 25,
            "gender": Advertisement.Gender.MALE,
            "height": 180,
            "weight": 78,
            "bust_size": "2.5",
            "region": "Toshkent",
            "city": "Chilonzor",
            "phone": "+998901110000",
            "telegram": "owner",
            "title": "Professional xizmat",
            "short_description": "Qisqa tavsif",
            "description": "To'liq tavsif",
            "category": self.category.pk,
            "hourly_price": 100000,
            "daily_price": 700000,
            "night_price": 500000,
            "service_at_my_place": "on",
            "service_outcall": "on",
            "working_hours": "10:00 - 20:00",
            "available_days": "Dushanba - Juma",
            "location_text": "Chilonzor",
            "contact_method": Advertisement.ContactMethod.BOTH,
            "terms": "on",
            "images": upload_image(),
        }

    def create_approved_ad(self):
        ad = Advertisement.objects.create(
            owner=self.user,
            first_name="Ali",
            last_name="Valiyev",
            age=25,
            gender=Advertisement.Gender.MALE,
            height=180,
            weight=78,
            bust_size=2.5,
            region="Toshkent",
            city="Chilonzor",
            phone="+998901110000",
            title="Professional xizmat",
            short_description="Qisqa tavsif",
            description="To'liq tavsif",
            category=self.category,
            hourly_price=100000,
            daily_price=700000,
            night_price=500000,
            service_at_my_place=True,
            service_outcall=True,
            working_hours="10:00 - 20:00",
            available_days="Dushanba - Juma",
            location_text="Chilonzor",
            contact_method=Advertisement.ContactMethod.BOTH,
            status=Advertisement.Status.APPROVED,
            published_at=timezone.now(),
        )
        AdvertisementImage.objects.create(advertisement=ad, image=upload_image(), is_main=True)
        return ad

    @override_settings(AD_SUBMISSION_REDIRECT_TO_TELEGRAM=False)
    def test_create_ad_starts_pending(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("advertisements:create"), self.ad_payload())
        ad = Advertisement.objects.get(title="Professional xizmat")
        self.assertRedirects(response, reverse("advertisements:submitted", args=[ad.pk]))
        self.assertEqual(ad.status, Advertisement.Status.PENDING)
        self.assertEqual(ad.images.count(), 1)

    @override_settings(
        ADMIN_TELEGRAM_USERNAME="admin_user",
        AD_SUBMISSION_REDIRECT_TO_TELEGRAM=True,
    )
    def test_create_ad_redirects_directly_to_admin_telegram(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("advertisements:create"), self.ad_payload())
        ad = Advertisement.objects.get(title="Professional xizmat")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://telegram.me/admin_user")
        self.assertEqual(ad.status, Advertisement.Status.PENDING)
        self.assertEqual(ad.images.count(), 1)

    @override_settings(AD_SUBMISSION_REDIRECT_TO_TELEGRAM=False)
    def test_create_ad_allows_negotiable_without_price(self):
        self.client.force_login(self.user)
        payload = self.ad_payload()
        payload["hourly_price"] = ""
        payload["daily_price"] = ""
        payload["night_price"] = ""
        payload["negotiable"] = "on"
        response = self.client.post(reverse("advertisements:create"), payload)
        ad = Advertisement.objects.get(title="Professional xizmat")
        self.assertRedirects(response, reverse("advertisements:submitted", args=[ad.pk]))
        self.assertTrue(ad.negotiable)
        self.assertIsNone(ad.hourly_price)
        self.assertIsNone(ad.daily_price)
        self.assertIsNone(ad.night_price)

    def test_create_ad_without_image_returns_to_image_step(self):
        self.client.force_login(self.user)
        payload = self.ad_payload()
        payload.pop("images")
        response = self.client.post(reverse("advertisements:create"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_step"], 3)
        self.assertContains(response, "Kamida 1 ta rasm yuklang.")

    def test_create_ad_without_price_returns_to_ad_step(self):
        self.client.force_login(self.user)
        payload = self.ad_payload()
        payload["hourly_price"] = ""
        payload["daily_price"] = ""
        payload["night_price"] = ""
        response = self.client.post(reverse("advertisements:create"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_step"], 2)
        self.assertContains(response, "Narx kiriting")

    def test_only_approved_ads_show_on_home(self):
        ad = self.create_approved_ad()
        draft = self.create_approved_ad()
        draft.status = Advertisement.Status.PENDING
        draft.title = "Pending"
        draft.save()
        response = self.client.get(reverse("advertisements:home"))
        self.assertContains(response, ad.title)
        self.assertNotContains(response, "Pending")

    def test_approved_ad_without_owner_permission_is_hidden(self):
        ad = self.create_approved_ad()
        self.user.profile.can_publish_ads = False
        self.user.profile.save()
        response = self.client.get(reverse("advertisements:home"))
        self.assertNotContains(response, ad.title)

    def test_owner_can_view_own_ad_without_publish_permission(self):
        ad = self.create_approved_ad()
        self.user.profile.can_publish_ads = False
        self.user.profile.save()
        self.client.force_login(self.user)
        response = self.client.get(reverse("advertisements:detail", args=[ad.pk]))
        self.assertEqual(response.status_code, 200)

    def test_approve_grants_owner_publish_permission(self):
        ad = self.create_approved_ad()
        ad.status = Advertisement.Status.PENDING
        ad.published_at = None
        ad.save()
        self.user.profile.can_publish_ads = False
        self.user.profile.save()

        ad.approve()
        self.user.profile.refresh_from_db()

        self.assertTrue(self.user.profile.can_publish_ads)
        self.assertEqual(Advertisement.objects.public().count(), 1)

    def test_search_and_filter(self):
        ad = self.create_approved_ad()
        response = self.client.get(reverse("advertisements:search"), {"region": "Toshkent", "min_age": 20})
        self.assertContains(response, ad.title)

    def test_contacts_are_visible_to_anonymous_visitors(self):
        ad = self.create_approved_ad()
        ad.telegram = "owner"
        ad.save(update_fields=["telegram"])

        home_response = self.client.get(reverse("advertisements:home"))
        self.assertContains(home_response, ad.phone)
        self.assertNotContains(home_response, "Login qiling")

        detail_response = self.client.get(reverse("advertisements:detail", args=[ad.pk]))
        self.assertContains(detail_response, ad.phone)
        self.assertContains(detail_response, "@owner")
        self.assertNotContains(detail_response, "Aloqa yashirilgan")

    def test_detail_telegram_username_links_to_profile(self):
        ad = self.create_approved_ad()
        ad.telegram = "@Elmira01"
        ad.save(update_fields=["telegram"])

        response = self.client.get(reverse("advertisements:detail", args=[ad.pk]))

        self.assertContains(
            response,
            '<a href="https://telegram.me/Elmira01" target="_blank" rel="noopener noreferrer">@Elmira01</a>',
            html=True,
        )

    def test_other_user_cannot_edit(self):
        ad = self.create_approved_ad()
        self.client.force_login(self.other)
        response = self.client.get(reverse("advertisements:update", args=[ad.pk]))
        self.assertEqual(response.status_code, 403)

    def test_premium_active_expires(self):
        ad = self.create_approved_ad()
        ad.is_premium = True
        ad.premium_until = timezone.now() - timezone.timedelta(days=1)
        ad.save()
        self.assertFalse(ad.premium_active)

    def test_main_image_uses_prefetched_images_without_extra_queries(self):
        ad = self.create_approved_ad()
        image_id = AdvertisementImage.objects.get(advertisement=ad).pk
        prefetched_ad = Advertisement.objects.visible().get(pk=ad.pk)

        with CaptureQueriesContext(connection) as captured:
            image = prefetched_ad.main_image
            self.assertIsNotNone(image)
            self.assertEqual(image.pk, image_id)
            self.assertEqual(prefetched_ad.main_image.pk, image_id)

        self.assertEqual(len(captured), 0)

    def test_uploaded_media_file_is_served(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root, SERVE_MEDIA_FILES=True):
                ad = self.create_approved_ad()
                image = ad.images.get()
                response = self.client.get(image.image.url)
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_ad_image_display_url_serves_database_copy(self):
        ad = self.create_approved_ad()
        image = ad.images.get()
        self.assertTrue(image.image_data)
        self.assertEqual(image.display_url, reverse("advertisements:image_file", args=[image.pk]))

        response = self.client.get(image.display_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"image-bytes")
        self.assertEqual(response["Content-Type"], "image/jpeg")

    @override_settings(ADMIN_TELEGRAM_USERNAME="admin_user")
    def test_submitted_redirects_to_admin_telegram(self):
        ad = self.create_approved_ad()
        self.client.force_login(self.user)
        response = self.client.get(reverse("advertisements:submitted", args=[ad.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://telegram.me/admin_user")

    @override_settings(ADMIN_TELEGRAM_USERNAME="https://t.me/admin_user")
    def test_submitted_accepts_admin_telegram_url(self):
        ad = self.create_approved_ad()
        self.client.force_login(self.user)
        response = self.client.get(reverse("advertisements:submitted", args=[ad.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://telegram.me/admin_user")
