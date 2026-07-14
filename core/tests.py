from django.test import TestCase
from django.urls import reverse


class SeoTests(TestCase):
    def test_home_page_uses_current_site_title(self):
        response = self.client.get(reverse("advertisements:home"))

        self.assertContains(response, "<title>UZQIZLAR: Bosh sahifa</title>", html=True)
        self.assertContains(response, 'meta name="description"')
        self.assertNotContains(response, "Dark Market")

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
