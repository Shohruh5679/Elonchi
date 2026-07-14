from pathlib import Path
import os
import sys
from urllib.parse import quote

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(
    BASE_DIR / ".env",
    override=os.getenv("DOTENV_OVERRIDE", "True").lower() in {"1", "true", "yes", "on"},
)

RUNNING_TESTS = "test" in sys.argv
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
DEBUG = os.getenv("DEBUG", "True").lower() in {"1", "true", "yes", "on"}
if RUNNING_TESTS:
    DEBUG = True
if not DEBUG and SECRET_KEY == "dev-only-change-me":
    raise ImproperlyConfigured("Production uchun SECRET_KEY env qiymatini yozing.")

RAILWAY_PUBLIC_DOMAIN = os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip()
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]
if RAILWAY_PUBLIC_DOMAIN and RAILWAY_PUBLIC_DOMAIN not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RAILWAY_PUBLIC_DOMAIN)
if RUNNING_TESTS and "testserver" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("testserver")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",
    "corsheaders",
    "accounts",
    "advertisements",
    "interactions",
    "payments",
    "telegram_verification",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "dark_marketplace.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "dark_marketplace.wsgi.application"


def railway_database_url():
    required = ["PGUSER", "PGPASSWORD", "PGHOST", "PGPORT", "PGDATABASE"]
    if not all(os.getenv(key) for key in required):
        return ""
    user = quote(os.getenv("PGUSER", ""))
    password = quote(os.getenv("PGPASSWORD", ""))
    host = os.getenv("PGHOST")
    port = os.getenv("PGPORT")
    database = quote(os.getenv("PGDATABASE", ""))
    return f"postgres://{user}:{password}@{host}:{port}/{database}"


DATABASE_URL_ENV = os.getenv("DATABASE_URL")
USE_SQLITE = os.getenv("USE_SQLITE", "False").lower() in {"1", "true", "yes", "on"}
USE_SQLITE_FOR_TESTS = (
    RUNNING_TESTS
    and os.getenv("USE_SQLITE_FOR_TESTS", "True").lower() in {"1", "true", "yes", "on"}
)
if USE_SQLITE or USE_SQLITE_FOR_TESTS:
    sqlite_name = os.getenv(
        "SQLITE_NAME",
        "test.sqlite3" if USE_SQLITE_FOR_TESTS else "db.sqlite3",
    )
    sqlite_path = Path(sqlite_name)
    if not sqlite_path.is_absolute():
        sqlite_path = BASE_DIR / sqlite_path
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": sqlite_path,
        }
    }
else:
    DATABASE_URL = (
        DATABASE_URL_ENV
        or railway_database_url()
        or "postgres://postgres:postgres@127.0.0.1:5432/dark_marketplace"
    )
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            ssl_require=os.getenv("DB_SSL_REQUIRE", "False").lower() == "true",
        )
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", BASE_DIR / "media"))
SERVE_MEDIA_FILES = os.getenv("SERVE_MEDIA_FILES", "True").lower() in {
    "1",
    "true",
    "yes",
    "on",
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:profile"
LOGOUT_REDIRECT_URL = "advertisements:home"

REST_FRAMEWORK = {
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticatedOrReadOnly"],
}

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if RAILWAY_PUBLIC_DOMAIN:
    railway_origin = f"https://{RAILWAY_PUBLIC_DOMAIN}"
    if railway_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(railway_origin)
if not DEBUG:
    for host in ALLOWED_HOSTS:
        if host in {"*", "127.0.0.1", "localhost"}:
            continue
        origin = f"https://{host}"
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() == "true"
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

MAX_UPLOAD_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}

SITE_URL = os.getenv("SITE_URL", "http://127.0.0.1:8000")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
PAYMENT_TELEGRAM_USERNAME = os.getenv("PAYMENT_TELEGRAM_USERNAME", "")
PUBLIC_TELEGRAM_URL = os.getenv(
    "PUBLIC_TELEGRAM_URL",
    "https://telegram.me/+9tgUdiumXzA4MTZi",
).strip()
DEFAULT_ADMIN_TELEGRAM_USERNAME = os.getenv(
    "DEFAULT_ADMIN_TELEGRAM_USERNAME",
    "vip_adminpop",
).strip()
AD_SUBMISSION_TELEGRAM_USERNAME = os.getenv("AD_SUBMISSION_TELEGRAM_USERNAME", "").strip()
ADMIN_TELEGRAM_USERNAME = (
    os.getenv("ADMIN_TELEGRAM_USERNAME", "").strip()
    or AD_SUBMISSION_TELEGRAM_USERNAME
    or DEFAULT_ADMIN_TELEGRAM_USERNAME
)
AD_SUBMISSION_REDIRECT_TO_TELEGRAM = (
    os.getenv("AD_SUBMISSION_REDIRECT_TO_TELEGRAM", "True").lower()
    in {"1", "true", "yes", "on"}
)
