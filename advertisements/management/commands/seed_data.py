from random import choice, randint, sample

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from faker import Faker
from PIL import Image, ImageDraw
from io import BytesIO

from advertisements.models import Advertisement, AdvertisementImage, Category
from interactions.models import Favorite, Like
from payments.models import PremiumPackage


User = get_user_model()
fake = Faker("en_US")


REGIONS = [
    ("Toshkent", "Chilonzor"),
    ("Toshkent", "Yunusobod"),
    ("Samarqand", "Samarqand"),
    ("Farg'ona", "Qo'qon"),
    ("Andijon", "Andijon"),
    ("Buxoro", "Buxoro"),
]


def sample_image(name, color):
    image = Image.new("RGB", (900, 1200), color)
    draw = ImageDraw.Draw(image)
    draw.rectangle((80, 80, 820, 1120), outline=(255, 255, 255), width=8)
    draw.text((120, 1040), "UZQIZLAR", fill=(255, 255, 255))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return ContentFile(buffer.getvalue(), name=name)


class Command(BaseCommand):
    help = "Create admin, users, categories, advertisements, likes and favorites."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_data faqat DEBUG=True demo muhitida ishlaydi.")
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@example.com",
                "first_name": "Admin",
                "last_name": "User",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("admin123321")
            admin.save()
        if created:
            admin.profile.phone = "+998900000000"
            admin.profile.telegram = "admin"
            admin.profile.telegram_verified = True
        admin.profile.can_publish_ads = True
        admin.profile.save()

        packages = [
            ("1 kunlik reklama", "1-day", 1, 100000),
            ("3 kunlik reklama", "3-day", 3, 300000),
            ("7 kunlik reklama", "7-day", 7, 700000),
            ("15 kunlik reklama", "15-day", 15, 1500000),
            ("30 kunlik reklama", "30-day", 30, 3000000),
        ]
        for name, code, days, price in packages:
            PremiumPackage.objects.update_or_create(
                code=code,
                defaults={"name": name, "days": days, "price": price, "is_active": True},
            )

        categories = []
        for name in ["Konsultatsiya", "Go'zallik", "Fitness", "Ta'lim", "Event", "Uy xizmati"]:
            category, _ = Category.objects.get_or_create(
                slug=name.lower().replace("'", "").replace(" ", "-"),
                defaults={"name": name},
            )
            categories.append(category)

        users = []
        for index in range(10):
            username = f"user{index + 1}"
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.com",
                    "first_name": fake.first_name(),
                    "last_name": fake.last_name(),
                },
            )
            if created:
                user.set_password("user12345")
                user.save()
                user.profile.phone = f"+9989{index + 1:08d}"
                user.profile.telegram = username
                user.profile.telegram_verified = index % 2 == 0
            user.profile.can_publish_ads = True
            user.profile.save()
            users.append(user)

        if Advertisement.objects.count() < 30:
            for index in range(30):
                owner = choice(users)
                region, city = choice(REGIONS)
                is_premium = index < 5
                ad = Advertisement.objects.create(
                    owner=owner,
                    first_name=owner.first_name or fake.first_name(),
                    last_name=owner.last_name or fake.last_name(),
                    age=randint(20, 38),
                    gender=choice([Advertisement.Gender.FEMALE, Advertisement.Gender.MALE]),
                    height=randint(155, 190),
                    weight=randint(50, 90),
                    bust_size=choice([1, 1.5, 2, 2.5, 3, 3.5]),
                    region=region,
                    city=city,
                    phone=owner.profile.phone,
                    telegram=owner.profile.telegram,
                    title=f"{choice(categories).name} xizmati #{index + 1}",
                    short_description="Professional va ishonchli xizmat e'loni.",
                    description=fake.paragraph(nb_sentences=8),
                    category=choice(categories),
                    hourly_price=randint(50, 200) * 1000,
                    daily_price=randint(300, 1200) * 1000,
                    night_price=randint(250, 900) * 1000,
                    negotiable=index % 4 == 0,
                    service_at_my_place=index % 3 != 0,
                    service_outcall=index % 2 == 0,
                    working_hours="10:00 - 20:00",
                    available_days="Dushanba - Shanba",
                    location_text=f"{region}, {city}",
                    contact_method=Advertisement.ContactMethod.BOTH,
                    status=Advertisement.Status.APPROVED,
                    is_premium=is_premium,
                    premium_until=timezone.now() + timezone.timedelta(days=7)
                    if is_premium
                    else None,
                    published_at=timezone.now(),
                )
                AdvertisementImage.objects.create(
                    advertisement=ad,
                    image=sample_image(
                        f"seed-{index + 1}.jpg",
                        (randint(40, 90), randint(20, 40), randint(60, 120)),
                    ),
                    is_main=True,
                    order=0,
                )

        ads = list(Advertisement.objects.filter(status=Advertisement.Status.APPROVED))
        for user in users:
            for ad in sample(ads, min(5, len(ads))):
                if ad.owner_id != user.id:
                    Like.objects.get_or_create(user=user, advertisement=ad)
            for ad in sample(ads, min(4, len(ads))):
                if ad.owner_id != user.id:
                    Favorite.objects.get_or_create(user=user, advertisement=ad)

        self.stdout.write(self.style.SUCCESS("Seed data tayyor. Admin: admin / admin123321"))
