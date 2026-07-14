from django.urls import path

from .views import PrivacyView, TermsView, favicon_ico, robots_txt, sitemap_xml

app_name = "core"

urlpatterns = [
    path("favicon.ico", favicon_ico, name="favicon"),
    path("robots.txt", robots_txt, name="robots"),
    path("sitemap.xml", sitemap_xml, name="sitemap"),
    path("terms/", TermsView.as_view(), name="terms"),
    path("privacy/", PrivacyView.as_view(), name="privacy"),
]
