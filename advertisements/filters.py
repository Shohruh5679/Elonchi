import django_filters
from django.db.models import Q
from django.utils import timezone

from .models import Advertisement


class AdvertisementFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(method="filter_q", label="Qidiruv")
    region = django_filters.CharFilter(field_name="region", lookup_expr="icontains")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    min_age = django_filters.NumberFilter(field_name="age", lookup_expr="gte")
    max_age = django_filters.NumberFilter(field_name="age", lookup_expr="lte")
    min_price = django_filters.NumberFilter(method="filter_min_price")
    max_price = django_filters.NumberFilter(method="filter_max_price")
    min_height = django_filters.NumberFilter(field_name="height", lookup_expr="gte")
    max_height = django_filters.NumberFilter(field_name="height", lookup_expr="lte")
    min_weight = django_filters.NumberFilter(field_name="weight", lookup_expr="gte")
    max_weight = django_filters.NumberFilter(field_name="weight", lookup_expr="lte")
    premium = django_filters.BooleanFilter(method="filter_premium")
    verified = django_filters.BooleanFilter(method="filter_verified")
    ordering = django_filters.OrderingFilter(
        fields=(
            ("created_at", "newest"),
            ("views_count", "views"),
            ("likes_count", "likes"),
            ("hourly_price", "price"),
        ),
        field_labels={
            "created_at": "Eng yangi",
            "views_count": "Eng ko'p ko'rilgan",
            "likes_count": "Eng ko'p like",
            "hourly_price": "Narx",
        },
        choices=(
            ("-newest", "Avval yangilari"),
            ("newest", "Avval eskilari"),
            ("-views", "Ko'p ko'rilgan"),
            ("views", "Kam ko'rilgan"),
            ("-likes", "Ko'p yoqtirilgan"),
            ("likes", "Kam yoqtirilgan"),
            ("price", "Narx: arzonidan"),
            ("-price", "Narx: qimmatidan"),
        ),
    )

    class Meta:
        model = Advertisement
        fields = ["q", "region", "city", "category", "premium", "verified"]

    def filter_q(self, queryset, name, value):
        return queryset.filter(
            Q(first_name__icontains=value)
            | Q(title__icontains=value)
            | Q(short_description__icontains=value)
        )

    def filter_min_price(self, queryset, name, value):
        return queryset.filter(Q(hourly_price__gte=value) | Q(daily_price__gte=value))

    def filter_max_price(self, queryset, name, value):
        return queryset.filter(Q(hourly_price__lte=value) | Q(daily_price__lte=value))

    def filter_verified(self, queryset, name, value):
        return queryset.filter(owner__profile__telegram_verified=value)

    def filter_premium(self, queryset, name, value):
        active = Q(is_premium=True, premium_until__gt=timezone.now())
        return queryset.filter(active) if value else queryset.exclude(active)
