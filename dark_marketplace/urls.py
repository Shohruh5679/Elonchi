from django.conf import settings
from django.contrib import admin
from django.http import Http404
from django.urls import include, path, re_path
from django.views.static import serve
from django_ratelimit.decorators import ratelimit

admin.site.login = ratelimit(key="ip", rate="5/m", method="POST", block=True)(admin.site.login)
admin.site.site_header = "BozorJoy boshqaruvi"
admin.site.site_title = "BozorJoy admin"
admin.site.index_title = "Platforma boshqaruvi"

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
    if path.startswith("advertisement_images/"):
        from advertisements.models import AdvertisementImage
        from advertisements.views import serve_ad_image
        from django.shortcuts import get_object_or_404
        image = get_object_or_404(AdvertisementImage, image=path)
        return serve_ad_image(request, image.pk)
    if not getattr(settings, "SERVE_MEDIA_FILES", settings.DEBUG):
        raise Http404
    if not path.startswith("avatars/"):
        raise Http404
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response


if not settings.MEDIA_URL.startswith(("http://", "https://")):
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve_media, name="media"),
    ]
