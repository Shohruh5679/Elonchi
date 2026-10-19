from django.urls import path

from .views import PrivacyView, TermsView, favicon_ico, robots_txt, sitemap_xml, health, ready

app_name = "core"

urlpatterns = [
    path("health/", health, name="health"),
    path("ready/", ready, name="ready"),
    path("favicon.ico", favicon_ico, name="favicon"),
    path("robots.txt", robots_txt, name="robots"),
    path("sitemap.xml", sitemap_xml, name="sitemap"),
    path("terms/", TermsView.as_view(), name="terms"),
    path("privacy/", PrivacyView.as_view(), name="privacy"),
]
