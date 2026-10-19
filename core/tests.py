from django.test import TestCase
from django.urls import reverse


class SeoTests(TestCase):
    def test_home_page_uses_current_site_title(self):
        response = self.client.get(reverse("advertisements:home"))

        self.assertContains(response, "<title>Elonchi: Bosh sahifa</title>", html=True)
        self.assertContains(response, 'meta name="description"')
        self.assertContains(response, '<meta property="og:site_name" content="Elonchi">', html=True)
        self.assertContains(response, "/static/img/elonchi-social.png")

    def test_robots_txt_points_to_sitemap(self):
        response = self.client.get(reverse("core:robots"))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/plain"))
        self.assertContains(response, "User-agent: *")
        self.assertContains(response, "Sitemap: http://testserver/sitemap.xml")

    def test_sitemap_xml_lists_public_pages(self):
        response = self.client.get(reverse("core:sitemap"))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/xml"))
        self.assertContains(response, "<loc>http://testserver/</loc>")
        self.assertContains(response, "<loc>http://testserver/search/</loc>")


class ProductionTests(TestCase):
    def test_rate_limit_has_html_and_json_responses(self):
        from django.test import RequestFactory
        from django.contrib.auth.models import AnonymousUser
        from django_ratelimit.exceptions import Ratelimited
        from .middleware import SecurityHeadersMiddleware
        middleware = SecurityHeadersMiddleware(lambda request: None)
        for accept, expected_type in [("text/html", "text/html"), ("application/json", "application/json")]:
            with self.subTest(accept=accept):
                request = RequestFactory().get("/accounts/login/", HTTP_ACCEPT=accept)
                request.user = AnonymousUser()
                response = middleware.process_exception(request, Ratelimited())
                self.assertEqual(response.status_code, 429)
                self.assertTrue(response["Content-Type"].startswith(expected_type))
                self.assertEqual(response["Retry-After"], "60")
                self.assertEqual(response["Cache-Control"], "no-store")

    def test_security_headers_are_present(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("object-src 'none'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertIn("no-store", response["Cache-Control"])

    def test_readiness_checks_database_and_cache(self):
        self.assertEqual(self.client.get(reverse("core:ready")).status_code, 200)
        from unittest.mock import patch
        with patch("core.views.cache.set", side_effect=ConnectionError("internal credentials")):
            response = self.client.get(reverse("core:ready"))
        self.assertEqual(response.status_code, 503)
        self.assertNotContains(response, "credentials", status_code=503)

    def test_production_configuration_rejects_insecure_values(self):
        import os
        import subprocess
        import sys
        baseline = dict(os.environ, DEBUG="False", USE_SQLITE="False",
            SECRET_KEY="test-only-0123456789-abcdefghijklmnopqrstuvwxyz-ABCDEFGHIJK",
            DATABASE_URL="postgres://test:test@localhost/test", REDIS_URL="redis://localhost/0",
            SITE_URL="https://example.com", ALLOWED_HOSTS="example.com", BOT_API_SECRET="")
        cases = [({"SECRET_KEY": "change-me"}, "SECRET_KEY"),
                 ({"ALLOWED_HOSTS": "*"}, "ALLOWED_HOSTS"),
                 ({"REDIS_URL": ""}, "REDIS_URL"),
                 ({"SITE_URL": "http://example.com"}, "SITE_URL"),
                 ({"USE_SQLITE": "True"}, "PostgreSQL")]
        for changes, expected in cases:
            with self.subTest(changes=changes):
                result = subprocess.run([sys.executable, "-c", "import elonchi.settings"],
                    env=dict(baseline, **changes), capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stderr)
