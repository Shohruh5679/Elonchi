from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse, JsonResponse
from django.db import connection
from django.core.cache import cache
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.shortcuts import render
from django.urls import reverse
from django.utils.html import escape
from django.views.generic import TemplateView

from advertisements.models import Advertisement


class TermsView(TemplateView):
    template_name = "core/terms.html"


class PrivacyView(TemplateView):
    template_name = "core/privacy.html"


def favicon_ico(request):
    favicon_path = Path(settings.BASE_DIR) / "static" / "img" / "favicon.ico"
    return FileResponse(favicon_path.open("rb"), content_type="image/x-icon")


def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse("core:sitemap"))
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


def sitemap_xml(request):
    static_urls = [
        (reverse("advertisements:home"), "daily", "1.0", ""),
        (reverse("advertisements:search"), "weekly", "0.8", ""),
        (reverse("core:terms"), "monthly", "0.3", ""),
        (reverse("core:privacy"), "monthly", "0.3", ""),
    ]
    ad_urls = [
        (
            ad.get_absolute_url(),
            "weekly",
            "0.7",
            (ad.published_at or ad.updated_at).date().isoformat()
            if (ad.published_at or ad.updated_at)
            else "",
        )
        for ad in Advertisement.objects.public()
        .only("pk", "published_at", "updated_at")
        .order_by("-published_at", "-updated_at")[:5000]
    ]
    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, changefreq, priority, lastmod in static_urls + ad_urls:
        xml.extend(
            [
                "  <url>",
                f"    <loc>{escape(request.build_absolute_uri(path))}</loc>",
                f"    <changefreq>{changefreq}</changefreq>",
                f"    <priority>{priority}</priority>",
            ]
        )
        if lastmod:
            xml.append(f"    <lastmod>{lastmod}</lastmod>")
        xml.append("  </url>")
    xml.append("</urlset>")
    return HttpResponse("\n".join(xml) + "\n", content_type="application/xml")


def permission_denied_view(request, exception=None):
    return render(request, "403.html", status=403)


def not_found_view(request, exception=None):
    return render(request, "404.html", status=404)


def server_error_view(request):
    return render(request, "500.html", status=500)


@require_safe
@never_cache
def health(request):
    return JsonResponse({"status": "ok"})


@require_safe
@never_cache
def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        cache.set("readiness", "ok", 10)
        if cache.get("readiness") != "ok":
            raise RuntimeError("Cache unavailable")
    except Exception:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})
