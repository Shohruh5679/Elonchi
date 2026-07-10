from django.urls import path

from .views import (
    PremiumActivateView,
    PremiumOrderDetailView,
    PremiumPackageListView,
    telegram_payment_confirm,
)

app_name = "payments"

urlpatterns = [
    path("", PremiumPackageListView.as_view(), name="packages"),
    path("activate/", PremiumActivateView.as_view(), name="activate"),
    path("orders/<str:order_code>/", PremiumOrderDetailView.as_view(), name="order_detail"),
    path("api/telegram-payment/", telegram_payment_confirm, name="telegram_payment"),
]
