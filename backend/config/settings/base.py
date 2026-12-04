import os
from pathlib import Path
from urllib.parse import urlsplit

from django.conf.global_settings import LANGUAGES as DJANGO_LANGUAGES
from django.conf.locale import LANG_INFO
from django.core.exceptions import ImproperlyConfigured

from apps.brands.registry import LANGUAGES as BRAND_LANGUAGES, SITES

BASE_DIR = Path(__file__).resolve().parents[2]


def required(name):
    value = os.environ.get(name)
    if not value:
        raise ImproperlyConfigured(f"Configure {name} in the backend environment.")
    return value


def env_list(name, default=""):
    return [part.strip() for part in os.getenv(name, default).split(",") if part.strip()]


def frontend_preview_origins(defaults=None, *, allow_http=False):
    origins = {}
    for brand in SITES:
        name = f"FRONTEND_{brand.upper()}_PREVIEW_ORIGIN"
        origin = os.getenv(name, (defaults or {}).get(brand, "")).strip()
        if not origin:
            continue
        try:
            url = urlsplit(origin)
            port = url.port
        except ValueError:
            raise ImproperlyConfigured(f"{name} must be a valid frontend origin.") from None
        allowed_scheme = url.scheme == "https" or allow_http and url.scheme == "http"
        if (not allowed_scheme or not url.hostname or port == 0 or url.username is not None or url.path not in ("", "/")
                or any(char.isspace() or char in "\\?#" for char in origin)):
            raise ImproperlyConfigured(f"{name} must be a frontend origin without credentials, a path, or a query.")
        origins[brand] = f"{url.scheme}://{url.netloc}"
    return origins


SECRET_KEY = required("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "en"
LANG_INFO.setdefault("prs", {"bidi": True, "code": "prs", "name": "Dari", "name_local": "دری"})
LANGUAGES = list({**dict(DJANGO_LANGUAGES), **BRAND_LANGUAGES}.items())
WAGTAIL_I18N_ENABLED = True
WAGTAIL_CONTENT_LANGUAGES = list(BRAND_LANGUAGES.items())
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_filters",
    "taggit",
    "modelcluster",
    "wagtail",
    "wagtail.admin",
    "wagtail.users",
    "wagtail.sites",
    "wagtail.images",
    "wagtail.documents",
    "wagtail.snippets",
    "wagtail.embeds",
    "wagtail.search",
    "wagtail.contrib.forms",
    "wagtail.contrib.redirects",
    "apps.brands.apps.BrandsConfig",
    "apps.content.apps.ContentConfig",
    "apps.inquiries.apps.InquiriesConfig",
    "apps.operations.apps.OperationsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.brands.middleware.ScopedAdminMiddleware",
]

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": required("POSTGRES_DB"),
    "USER": required("POSTGRES_USER"),
    "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
    "HOST": os.getenv("POSTGRES_HOST", "127.0.0.1"),
    "PORT": os.getenv("POSTGRES_PORT", "5432"),
    "CONN_HEALTH_CHECKS": True,
    "OPTIONS": {
        "connect_timeout": 5,
        "sslmode": os.getenv("POSTGRES_SSLMODE", "prefer"),
        **({"sslrootcert": cert} if (cert := os.getenv("POSTGRES_SSLROOTCERT")) else {}),
    },
    "TEST": {"NAME": os.getenv("POSTGRES_TEST_DB")},
}}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator", "MinimumLengthValidator",
        "CommonPasswordValidator", "NumericPasswordValidator",
    )
]

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "var" / "static"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_ROOT = Path(os.getenv("BACKEND_MEDIA_ROOT", BASE_DIR / "var" / "private-media"))
RECOVERY_MODE = False
PRIVATE_MEDIA_ACCEL_PREFIX = ""
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "private_media": {
        "BACKEND": "apps.content.storage.PrivateMediaStorage",
        "OPTIONS": {"file_permissions_mode": 0o640, "directory_permissions_mode": 0o2750},
    },
}
WAGTAIL_SITE_NAME = "Automex & Infinity"
WAGTAILADMIN_BASE_URL = os.getenv("DJANGO_ADMIN_URL", "http://127.0.0.1:8000")

FRONTEND_TOKENS = {brand: os.getenv(f"FRONTEND_{brand.upper()}_TOKEN", "") for brand in SITES}
QUOTE_LIMIT_PER_MINUTE = 120
OPS_ALERT_URL = os.getenv("OPS_ALERT_URL", "")
OPS_ALERT_TOKEN = os.getenv("OPS_ALERT_TOKEN", "")
if OPS_ALERT_URL:
    _ops_endpoint = urlsplit(OPS_ALERT_URL)
    if _ops_endpoint.scheme != "https" or not _ops_endpoint.hostname or _ops_endpoint.username:
        raise ImproperlyConfigured("OPS_ALERT_URL must be an HTTPS endpoint without credentials in the URL.")
_configured_tokens = [token for token in FRONTEND_TOKENS.values() if token]
if len(set(_configured_tokens)) != len(_configured_tokens) or any(
    len(token) < 32 or not token.isascii() or not token.isprintable() or any(char.isspace() for char in token)
    for token in _configured_tokens
):
    raise ImproperlyConfigured("Configure a distinct ASCII bearer token of at least 32 characters per frontend.")


# Set both addresses per brand to enable replies from the inquiry detail.
INQUIRY_REPLY_ADDRESSES = {
    brand: (
        os.getenv(f"INQUIRY_REPLY_{brand.upper()}_FROM", "").strip(),
        os.getenv(f"INQUIRY_REPLY_{brand.upper()}_REPLY_TO", "").strip(),
    )
    for brand in SITES
}
