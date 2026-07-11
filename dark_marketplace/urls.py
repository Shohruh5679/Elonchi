from django.conf import settings
from django.contrib import admin
from django.http import Http404
from django.urls import include, path, re_path
from django.views.static import serve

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


def serve_media(request, path):
    if not getattr(settings, "SERVE_MEDIA_FILES", settings.DEBUG):
        raise Http404
    return serve(request, path, document_root=settings.MEDIA_ROOT)


if not settings.MEDIA_URL.startswith(("http://", "https://")):
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve_media, name="media"),
    ]
