import django_filters
from django.db.models import Q
from django.utils import timezone

from .models import Advertisement, Category


class AdvertisementFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(method="filter_q", label="Qidiruv")
    region = django_filters.CharFilter(field_name="region", lookup_expr="icontains")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    category = django_filters.ModelChoiceFilter(queryset=Category.objects.filter(is_active=True))
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte", min_value=0)
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte", min_value=0)
    min_area = django_filters.NumberFilter(field_name="property_area", lookup_expr="gte", min_value=0)
    rooms = django_filters.NumberFilter(field_name="rooms", min_value=1)
    min_year = django_filters.NumberFilter(field_name="vehicle_year", lookup_expr="gte", min_value=1900)
    max_mileage = django_filters.NumberFilter(field_name="mileage", lookup_expr="lte", min_value=0)
    premium = django_filters.BooleanFilter(method="filter_premium")
    verified = django_filters.BooleanFilter(method="filter_verified")
    ordering = django_filters.OrderingFilter(
        fields=(
            ("created_at", "newest"),
            ("views_count", "views"),
            ("likes_count", "likes"),
            ("price", "price"),
        ),
        field_labels={
            "created_at": "Eng yangi",
            "views_count": "Eng ko'p ko'rilgan",
            "likes_count": "Eng ko'p like",
            "price": "Narx",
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
        fields = ["q", "region", "city", "category", "listing_type", "condition", "currency", "price_unit", "premium", "verified"]

    def filter_q(self, queryset, name, value):
        return queryset.filter(
            Q(title__icontains=value)
            | Q(short_description__icontains=value)
            | Q(description__icontains=value)
            | Q(category__name__icontains=value)
            | Q(vehicle_make__icontains=value)
            | Q(vehicle_model__icontains=value)
        )

    def filter_verified(self, queryset, name, value):
        return queryset.filter(owner__profile__telegram_verified=value)

    def filter_premium(self, queryset, name, value):
        active = Q(is_premium=True, premium_until__gt=timezone.now())
        return queryset.filter(active) if value else queryset.exclude(active)
