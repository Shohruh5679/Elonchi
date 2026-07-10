from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

handler403 = "core.views.permission_denied_view"
handler404 = "core.views.not_found_view"
handler500 = "core.views.server_error_view"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("advertisements.urls")),
    path("accounts/", include("accounts.urls")),
    path("interactions/", include("interactions.urls")),
    path("premium/", include("payments.urls")),
    path("telegram/", include("telegram_verification.urls")),
    path("", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
