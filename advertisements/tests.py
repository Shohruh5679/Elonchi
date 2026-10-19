from tempfile import TemporaryDirectory
from io import BytesIO
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit
from PIL import Image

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
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "red").save(buffer, "JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


class AdvertisementTests(TestCase):
    def setUp(self):
        temporary_media = TemporaryDirectory()
        self.addCleanup(temporary_media.cleanup)
        media_settings = override_settings(MEDIA_ROOT=temporary_media.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        from django.core.cache import cache
        cache.clear()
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
            "contact_name": "Ali",

            "region": "Toshkent",
            "city": "Chilonzor",
            "phone": "+998901110000",
            "telegram": "owner",
            "title": "Professional xizmat",
            "short_description": "Qisqa tavsif",
            "description": "To'liq tavsif",
            "category": self.category.pk,
            "listing_type": "service", "currency": "UZS", "price_unit": "total",
            "price": 100000,

            "contact_method": Advertisement.ContactMethod.BOTH,
            "terms": "on",
            "images": upload_image(),
        }

    def create_approved_ad(self):
        ad = Advertisement.objects.create(
            owner=self.user,
            contact_name="Ali",

            region="Toshkent",
            city="Chilonzor",
            phone="+998901110000",
            title="Professional xizmat",
            short_description="Qisqa tavsif",
            description="To'liq tavsif",
            category=self.category,
            price=100000,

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
        payload["price"] = ""

        payload["negotiable"] = "on"
        response = self.client.post(reverse("advertisements:create"), payload)
        ad = Advertisement.objects.get(title="Professional xizmat")
        self.assertRedirects(response, reverse("advertisements:submitted", args=[ad.pk]))
        self.assertTrue(ad.negotiable)
        self.assertIsNone(ad.price)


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
        payload["price"] = ""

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
        response = self.client.get(reverse("advertisements:search"), {"region": "Toshkent", "min_price": 20000})
        self.assertContains(response, ad.title)

    def test_premium_filter_excludes_expired_ads(self):
        from .filters import AdvertisementFilter
        active = self.create_approved_ad()
        active.is_premium = True
        active.premium_until = timezone.now() + timezone.timedelta(days=1)
        active.save()
        expired = self.create_approved_ad()
        expired.is_premium = True
        expired.premium_until = timezone.now() - timezone.timedelta(days=1)
        expired.save()
        ordinary = self.create_approved_ad()
        queryset = Advertisement.objects.public()
        self.assertEqual(set(AdvertisementFilter({"premium": "true"}, queryset=queryset).qs.values_list("pk", flat=True)), {active.pk})
        self.assertEqual(set(AdvertisementFilter({"premium": "false"}, queryset=queryset).qs.values_list("pk", flat=True)), {expired.pk, ordinary.pk})

    def test_verified_filter_supports_both_choices(self):
        from .filters import AdvertisementFilter
        verified = self.create_approved_ad()
        self.user.profile.telegram_verified = True
        self.user.profile.save()
        unverified = self.create_approved_ad()
        unverified.owner = self.other
        unverified.save()
        self.other.profile.can_publish_ads = True
        self.other.profile.save()
        queryset = Advertisement.objects.public()
        self.assertEqual(set(AdvertisementFilter({"verified": "true"}, queryset=queryset).qs.values_list("pk", flat=True)), {verified.pk})
        self.assertEqual(set(AdvertisementFilter({"verified": "false"}, queryset=queryset).qs.values_list("pk", flat=True)), {unverified.pk})

    def test_search_pagination_preserves_filters(self):
        for _ in range(13):
            self.create_approved_ad()
        params = {"q": "Professional", "region": "Toshkent", "min_price": "20000", "ordering": "-price"}
        response = self.client.get(reverse("advertisements:search"), params)

        class PaginationLinks(HTMLParser):
            links = []

            def handle_starttag(self, tag, attrs):
                href = dict(attrs).get("href", "")
                if tag == "a" and parse_qs(urlsplit(href).query).get("page") == ["2"]:
                    self.links.append(href)

        parser = PaginationLinks()
        parser.feed(response.content.decode())
        self.assertEqual(len(parser.links), 1)
        self.assertEqual(parse_qs(urlsplit(parser.links[0]).query), {**{key: [value] for key, value in params.items()}, "page": ["2"]})
        next_response = self.client.get(reverse("advertisements:search") + parser.links[0])
        self.assertEqual(next_response.status_code, 200)
        self.assertEqual(len(next_response.context["ads"]), 1)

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
                self.assertTrue(response.content.startswith(b"\xff\xd8"))

    def test_ad_image_display_url_serves_database_copy(self):
        ad = self.create_approved_ad()
        image = ad.images.get()
        self.assertTrue(image.image_data)
        self.assertEqual(image.display_url, reverse("advertisements:image_file", args=[image.pk]))

        response = self.client.get(image.display_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"\xff\xd8"))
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

    def test_fake_image_is_rejected_before_ad_is_saved(self):
        self.client.force_login(self.user)
        payload = self.ad_payload()
        payload["images"] = SimpleUploadedFile("fake.jpg", b"<script>alert(1)</script>", content_type="image/jpeg")
        response = self.client.post(reverse("advertisements:create"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_step"], 3)
        self.assertFalse(Advertisement.objects.exists())

    def test_private_images_require_ad_visibility_on_both_routes(self):
        ad = self.create_approved_ad()
        ad.status = Advertisement.Status.PENDING
        ad.save()
        image = ad.images.get()
        for url in (image.display_url, image.image.url):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.user)
        response = self.client.get(image.display_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])

    def test_revoking_owner_permission_hides_image(self):
        ad = self.create_approved_ad()
        image = ad.images.get()
        self.assertEqual(self.client.get(image.display_url).status_code, 200)
        self.user.profile.can_publish_ads = False
        self.user.profile.save()
        self.assertEqual(self.client.get(image.display_url).status_code, 404)

    def test_upload_is_reencoded_and_original_name_discarded(self):
        ad = self.create_approved_ad()
        original = upload_image("attack.jpg")
        original.file.seek(0, 2)
        original.file.write(b"<script>bad</script>")
        original.seek(0)
        image = AdvertisementImage.objects.create(advertisement=ad, image=original)
        self.assertNotIn("attack", image.image.name)
        self.assertNotIn(b"<script>", bytes(image.image_data))
        self.assertTrue(bytes(image.image_data).startswith(b"\xff\xd8"))

    def test_anonymous_submitted_page_redirects_to_login(self):
        ad = self.create_approved_ad()
        response = self.client.get(reverse("advertisements:submitted", args=[ad.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("accounts:login")))

    def test_forwarded_ip_cannot_crash_detail_view(self):
        ad = self.create_approved_ad()
        response = self.client.get(ad.get_absolute_url(), HTTP_X_FORWARDED_FOR="invalid-ip")
        self.assertEqual(response.status_code, 200)

    def test_deleting_ad_removes_uploaded_files_after_commit(self):
        ad = self.create_approved_ad()
        image = ad.images.get()
        storage, name = image.image.storage, image.image.name
        self.assertTrue(storage.exists(name))
        with self.captureOnCommitCallbacks(execute=True):
            ad.delete()
        self.assertFalse(storage.exists(name))

    def test_property_listing_creates_without_personal_profile_fields(self):
        self.client.force_login(self.user)
        payload = self.ad_payload()
        payload.update(category=Category.objects.get(slug="uy-joy").pk, listing_type="rent",
                       title="Ikki xonali kvartira", property_area="64.50", rooms=2,
                       currency="USD", price="500.50", price_unit="month")
        response = self.client.post(reverse("advertisements:create"), payload)
        self.assertEqual(response.status_code, 302)
        ad = Advertisement.objects.get(title="Ikki xonali kvartira")
        self.assertEqual(str(ad.property_area), "64.50")
        self.assertEqual(str(ad.price), "500.50")
        self.assertEqual(ad.rooms, 2)
        self.assertEqual(ad.currency, "USD")
        self.assertEqual(ad.status, Advertisement.Status.PENDING)

    def test_vehicle_fields_and_future_year_validation(self):
        from .forms import AdvertisementForm
        payload = self.ad_payload()
        payload.update(category=Category.objects.get(slug="transport").pk, listing_type="sale",
                       vehicle_make="Chevrolet", vehicle_model="Cobalt", vehicle_year=2023, mileage=0)
        form = AdvertisementForm(payload)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["mileage"], 0)
        payload["vehicle_year"] = timezone.localdate().year + 5
        form = AdvertisementForm(payload)
        self.assertFalse(form.is_valid())
        self.assertIn("vehicle_year", form.errors)

    def test_unrelated_category_fields_are_cleared(self):
        from .forms import AdvertisementForm
        payload = self.ad_payload()
        payload.update(property_area=50, rooms=2, vehicle_make="Chevrolet", vehicle_year=2023, mileage=5000)
        form = AdvertisementForm(payload)
        self.assertTrue(form.is_valid(), form.errors)
        for name in ["property_area", "rooms", "vehicle_year", "mileage"]:
            self.assertIsNone(form.cleaned_data[name])
        self.assertEqual(form.cleaned_data["vehicle_make"], "")

    def test_price_zero_is_allowed_and_negative_price_is_rejected(self):
        from .forms import AdvertisementForm
        payload = self.ad_payload()
        payload["price"] = 0
        form = AdvertisementForm(payload)
        self.assertTrue(form.is_valid(), form.errors)
        payload["price"] = -1
        form = AdvertisementForm(payload)
        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_inactive_category_cannot_be_posted_or_publicly_viewed(self):
        from .forms import AdvertisementForm
        ad = self.create_approved_ad()
        image = ad.images.get()
        self.category.is_active = False
        self.category.save()
        form = AdvertisementForm(self.ad_payload())
        self.assertFalse(form.is_valid())
        self.assertIn("category", form.errors)
        self.assertNotContains(self.client.get(reverse("advertisements:home")), ad.title)
        self.assertEqual(self.client.get(ad.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(image.display_url).status_code, 404)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(ad.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(image.display_url).status_code, 404)
        self.assertNotContains(self.client.get(reverse("advertisements:my_ads")), ad.title)

    def test_marketplace_filters_keep_currency_category_and_price_together(self):
        from .filters import AdvertisementFilter
        property_ad = self.create_approved_ad()
        property_ad.category = Category.objects.get(slug="uy-joy")
        property_ad.price = 500
        property_ad.currency = "USD"
        property_ad.rooms = 2
        property_ad.property_area = 65
        property_ad.save()
        other = self.create_approved_ad()
        other.price = 500
        other.save()
        result = AdvertisementFilter({"category": property_ad.category_id, "currency": "USD", "min_price": 400,
                                      "max_price": 600, "rooms": 2, "min_area": 60}, queryset=Advertisement.objects.public()).qs
        self.assertEqual(list(result.values_list("pk", flat=True)), [property_ad.pk])

    def test_vehicle_search_matches_make_and_filters_mileage(self):
        from .filters import AdvertisementFilter
        ad = self.create_approved_ad()
        ad.category = Category.objects.get(slug="transport")
        ad.vehicle_make = "Chevrolet"
        ad.vehicle_year = 2023
        ad.mileage = 25000
        ad.save()
        queryset = Advertisement.objects.public()
        self.assertEqual(AdvertisementFilter({"q": "Chevrolet", "min_year": 2022, "max_mileage": 30000}, queryset=queryset).qs.get(), ad)
        self.assertFalse(AdvertisementFilter({"max_mileage": 20000}, queryset=queryset).qs.exists())

    def test_contact_preferences_are_respected(self):
        ad = self.create_approved_ad()
        ad.telegram = "seller_handle"
        ad.contact_method = Advertisement.ContactMethod.TELEGRAM
        ad.save()
        response = self.client.get(ad.get_absolute_url())
        self.assertContains(response, "@seller_handle")
        self.assertNotContains(response, f'tel:{ad.phone}')
        ad.contact_method = Advertisement.ContactMethod.PHONE
        ad.save()
        response = self.client.get(ad.get_absolute_url())
        self.assertContains(response, f'tel:{ad.phone}')
        self.assertNotContains(response, "@seller_handle")

    def test_telegram_contact_requires_valid_username(self):
        from .forms import AdvertisementForm
        payload = self.ad_payload()
        payload.update(contact_method="telegram", telegram="https://evil.example/contact")
        form = AdvertisementForm(payload)
        self.assertFalse(form.is_valid())
        self.assertIn("telegram", form.errors)

    def test_marketplace_has_all_categories_and_no_dating_form_fields(self):
        from .catalog import MARKETPLACE_CATEGORIES
        from .forms import AdvertisementForm
        for slug, name, kind in MARKETPLACE_CATEGORIES:
            self.assertTrue(Category.objects.filter(slug=slug, kind=kind, is_active=True).exists())
        fields = AdvertisementForm().fields
        for removed in ["age", "birth_date", "gender", "height", "weight", "bust_size", "night_price"]:
            self.assertNotIn(removed, fields)
        response = self.client.get(reverse("advertisements:home"))
        self.assertContains(response, "BozorJoy")
        for old in ["UZQIZLAR", "tanishuv", "Anketa", "18+"]:
            self.assertNotContains(response, old)

    def test_switch_migration_archives_existing_listings_and_keeps_categories_separate(self):
        import importlib
        from django.apps import apps
        from types import SimpleNamespace
        ad = self.create_approved_ad()
        old_category = Category.objects.get(slug="uy-joy")
        ad.category = old_category
        ad.save()
        migration = importlib.import_module("advertisements.migrations.0005_marketplace_categories")
        migration.switch_to_marketplace(apps, SimpleNamespace(connection=connection))
        ad.refresh_from_db()
        old_category.refresh_from_db()
        self.assertEqual(ad.status, Advertisement.Status.ARCHIVED)
        self.assertFalse(old_category.is_active)
        self.assertNotEqual(Category.objects.get(slug="uy-joy").pk, old_category.pk)
        self.assertEqual(Category.objects.filter(is_active=True).count(), 12)

    def test_money_preserves_fractional_price(self):
        from decimal import Decimal
        from core.templatetags.ui import money
        self.assertEqual(money(Decimal("500.50")), "500.5")
        self.assertEqual(money(Decimal("1000000")), "1 000 000")
        self.assertEqual(money(0), "0")
