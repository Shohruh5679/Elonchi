import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Create a new superuser from DJANGO_SUPERUSER_*; never modify existing users."

    @transaction.atomic
    def handle(self, *args, **options):
        username = os.getenv("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.getenv("DJANGO_SUPERUSER_PASSWORD", "")
        email = os.getenv("DJANGO_SUPERUSER_EMAIL", "").strip()

        if not username or not password:
            self.stdout.write("DJANGO_SUPERUSER_USERNAME/PASSWORD topilmadi, admin yaratilmadi.")
            return

        User = get_user_model()
        if User.objects.filter(username__iexact=username).exists():
            self.stdout.write("Mavjud foydalanuvchi o'zgartirilmadi.")
            return
        candidate = User(username=username, email=email)
        try:
            validate_password(password, candidate)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        user = User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )

        profile = getattr(user, "profile", None)
        if profile:
            profile.can_publish_ads = True
            profile.save(update_fields=["can_publish_ads", "updated_at"])

        self.stdout.write(self.style.SUCCESS(f"Superuser {username} yaratildi."))
