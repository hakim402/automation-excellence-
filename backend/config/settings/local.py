import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

env_file = Path(__file__).resolve().parents[2] / ".env"
# Keep the SMTP password literal even when it contains dotenv interpolation syntax.
if (smtp_password := dotenv_values(env_file, interpolate=False).get("INQUIRY_SMTP_PASSWORD")) is not None:
    os.environ.setdefault("INQUIRY_SMTP_PASSWORD", smtp_password)
load_dotenv(env_file)
os.environ.setdefault("POSTGRES_DB", "automex_infinity_db")
os.environ.setdefault("POSTGRES_USER", "postgres")

from .base import *  # noqa: E402,F403

FRONTEND_PREVIEW_ORIGINS = frontend_preview_origins(
    {"automex": "http://127.0.0.1:4321", "infinity": "http://127.0.0.1:4322"}, allow_http=True,
)

DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]", *ALLOWED_HOSTS]
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

if os.getenv("DJANGO_LOCAL_SMTP_ENABLED") == "true":
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = required("INQUIRY_SMTP_HOST")
    EMAIL_PORT = int(os.getenv("INQUIRY_SMTP_PORT", "587"))
    EMAIL_HOST_USER = required("INQUIRY_SMTP_USER")
    EMAIL_HOST_PASSWORD = required("INQUIRY_SMTP_PASSWORD")
    EMAIL_USE_TLS = True
    EMAIL_TIMEOUT = 10
    DEFAULT_FROM_EMAIL = required("INQUIRY_FROM_EMAIL")
