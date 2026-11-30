from .base import *  # noqa: F403

FRONTEND_PREVIEW_ORIGINS = frontend_preview_origins({brand: f"https://{site.hostname}" for brand, site in SITES.items()})

required("POSTGRES_PASSWORD")
for brand, token in FRONTEND_TOKENS.items():
    if not token:
        required(f"FRONTEND_{brand.upper()}_TOKEN")
WAGTAILADMIN_BASE_URL = required("DJANGO_ADMIN_URL")
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Configure explicit DJANGO_ALLOWED_HOSTS.")
if not WAGTAILADMIN_BASE_URL.startswith("https://"):
    raise ImproperlyConfigured("DJANGO_ADMIN_URL must use HTTPS.")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31_536_000
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
DATABASES["default"]["CONN_MAX_AGE"] = 60
PRIVATE_MEDIA_ACCEL_PREFIX = "/_private_media/"
EMAIL_HOST = os.getenv("INQUIRY_SMTP_HOST", "localhost")
EMAIL_PORT = int(os.getenv("INQUIRY_SMTP_PORT", "587"))
EMAIL_HOST_USER = os.getenv("INQUIRY_SMTP_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("INQUIRY_SMTP_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("INQUIRY_SMTP_TLS", "true").lower() == "true"
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.getenv("INQUIRY_FROM_EMAIL", "webmaster@localhost")
