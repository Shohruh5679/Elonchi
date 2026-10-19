from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from PIL import Image, ImageDraw

from advertisements.catalog import MARKETPLACE_CATEGORIES
from advertisements.models import Advertisement, AdvertisementImage, Category


DEMO_LISTINGS = [
    ("uy-joy", "Yunusobodda 2 xonali kvartira", 68000, "USD", "sale", {"property_area": 64, "rooms": 2}),
    ("transport", "Chevrolet Cobalt, 2023", 14500, "USD", "sale", {"vehicle_make": "Chevrolet", "vehicle_model": "Cobalt", "vehicle_year": 2023, "mileage": 28000}),
    ("elektronika", "Ish va o'qish uchun noutbuk", 5200000, "UZS", "sale", {}),
    ("ish", "Do'konga savdo maslahatchisi", 4500000, "UZS", "job", {"price_unit": "month"}),
    ("xizmatlar", "Uy ta'miri va usta xizmatlari", 250000, "UZS", "service", {}),
    ("uy-va-bog", "Mehmonxona uchun qulay divan", 3200000, "UZS", "sale", {}),
    ("kiyim", "Kundalik sport oyoq kiyimi", 350000, "UZS", "sale", {}),
    ("bolalar", "Bolalar aravachasi", 1200000, "UZS", "sale", {}),
    ("sport", "Shahar uchun velosiped", 2100000, "UZS", "sale", {}),
    ("hayvonlar", "Akvarium va jihozlar", 600000, "UZS", "sale", {}),
    ("biznes", "Do'kon uchun savdo javonlari", 2800000, "UZS", "sale", {}),
    ("boshqa", "Kitoblar to'plami", 150000, "UZS", "sale", {}),
    ("uy-joy", "Markazda ofis ijarasi", 600, "USD", "rent", {"property_area": 85, "rooms": 3, "price_unit": "month"}),
    ("transport", "Chevrolet Tracker, 2024", 21000, "USD", "sale", {"vehicle_make": "Chevrolet", "vehicle_model": "Tracker", "vehicle_year": 2024, "mileage": 12000}),
    ("elektronika", "Yangi smartfon, 256 GB", 4200000, "UZS", "sale", {"condition": "new"}),
    ("uy-va-bog", "Yog'och ish stoli", 980000, "UZS", "sale", {}),
]


def sample_image(index, kind):
    image = Image.new("RGB", (960, 720), ["#c3d0bb", "#b7d0cb", "#dcc8b0", "#c6c6dc"][index % 4])
    draw = ImageDraw.Draw(image)
    ink, light = "#26392f", "#f4f3e7"
    draw.ellipse((120, 75, 840, 795), fill=light)
    if kind == "property":
        draw.polygon([(270, 330), (480, 160), (690, 330)], fill=ink)
        draw.rectangle((310, 330, 650, 550), fill="#718e68")
        draw.rectangle((450, 400, 525, 550), fill=ink)
        draw.rectangle((345, 365, 410, 430), fill=light)
        draw.rectangle((560, 365, 620, 430), fill=light)
    elif kind == "vehicle":
        draw.polygon([(230, 390), (350, 260), (590, 260), (730, 390)], fill="#527b76")
        draw.rounded_rectangle((180, 380, 780, 510), radius=40, fill=ink)
        draw.polygon([(340, 370), (390, 285), (470, 285), (470, 370)], fill=light)
        draw.polygon([(495, 285), (570, 285), (655, 370), (495, 370)], fill=light)
        for x in (310, 650):
            draw.ellipse((x-55, 455, x+55, 565), fill=ink)
            draw.ellipse((x-26, 484, x+26, 536), fill=light)
    else:
        draw.rounded_rectangle((300, 220, 660, 500), radius=25, fill=ink)
        draw.rectangle((325, 245, 635, 465), fill="#718e68")
        draw.polygon([(300, 505), (660, 505), (725, 555), (235, 555)], fill=ink)
        draw.line((400, 555, 560, 555), fill=light, width=8)
    draw.text((35, 30), "BozorJoy / DEMO", fill=ink, font_size=28)
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=88)
    return ContentFile(buffer.getvalue(), name=f"bozorjoy-demo-{index}.jpg")


class Command(BaseCommand):
    help = "Create clearly marked local marketplace demo listings. Does not create an admin."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_data faqat DEBUG=True demo muhitida ishlaydi.")
        categories = {}
        for index, (slug, name, kind) in enumerate(MARKETPLACE_CATEGORIES):
            categories[slug], _ = Category.objects.get_or_create(
                slug=slug, defaults={"name": name, "kind": kind, "sort_order": index})
        user, created = get_user_model().objects.get_or_create(username="bozorjoy_demo")
        if created:
            user.set_password("Local-demo-only-42!")
            user.save()
            user.profile.can_publish_ads = True
            user.profile.save()
        count = 0
        for index, (slug, title, price, currency, listing_type, extras) in enumerate(DEMO_LISTINGS):
            title = "[Demo] " + title
            if Advertisement.objects.filter(owner=user, title=title, category__is_active=True).exists():
                continue
            ad = Advertisement.objects.create(
                owner=user, contact_name="BozorJoy demo", category=categories[slug], title=title,
                short_description="Bu namuna e'lon. Haqiqiy savdo taklifi emas.",
                description="BozorJoy imkoniyatlarini sinash uchun yaratilgan namuna. Bu e'londan xarid qilish mumkin emas.",
                region="Toshkent", city=["Yunusobod", "Chilonzor", "Mirzo Ulug'bek"][index % 3],
                phone="+998000000000", price=price, currency=currency, listing_type=listing_type,
                status=Advertisement.Status.APPROVED, published_at=timezone.now(), **extras)
            AdvertisementImage.objects.create(advertisement=ad, image=sample_image(index, categories[slug].kind), is_main=True)
            count += 1
        self.stdout.write(self.style.SUCCESS(f"{count} ta demo e'lon yaratildi. Demo hisob: bozorjoy_demo / Local-demo-only-42!"))
