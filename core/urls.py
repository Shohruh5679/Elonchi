from django.urls import path

from .views import PrivacyView, TermsView

app_name = "core"

urlpatterns = [
    path("terms/", TermsView.as_view(), name="terms"),
    path("privacy/", PrivacyView.as_view(), name="privacy"),
]
