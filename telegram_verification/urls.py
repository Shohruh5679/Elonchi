from django.urls import path

from .views import bot_verify, create_token

app_name = "telegram_verification"

urlpatterns = [
    path("verify/", create_token, name="verify"),
    path("api/verify/", bot_verify, name="bot_verify"),
]
