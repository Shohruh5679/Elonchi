from django.http import JsonResponse
from django.shortcuts import render
from django_ratelimit.exceptions import Ratelimited
from django.utils.deprecation import MiddlewareMixin


class SecurityHeadersMiddleware(MiddlewareMixin):
    def process_exception(self, request, exception):
        if isinstance(exception, Ratelimited):
            wants_json = request.headers.get("X-Requested-With") == "XMLHttpRequest" or (
                request.accepts("application/json") and not request.accepts("text/html")
            )
            if wants_json:
                response = JsonResponse(
                    {"ok": False, "error": "Juda ko'p urinish. Keyinroq qayta urinib ko'ring."},
                    status=429,
                )
            else:
                response = render(request, "429.html", status=429)
            response["Retry-After"] = "60"
            response["Cache-Control"] = "no-store"
            return response

    def process_response(self, request, response):
        if request.path.startswith(("/accounts/", "/premium/", "/telegram/", "/admin/")):
            response["Cache-Control"] = "private, no-store"
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
        )
        return response
