import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
os.environ.setdefault("POSTGRES_DB", "automex_infinity_db")
os.environ.setdefault("POSTGRES_USER", "postgres")

from .base import *  # noqa: E402,F403

FRONTEND_PREVIEW_ORIGINS = frontend_preview_origins(
    {"automex": "http://127.0.0.1:4321", "infinity": "http://127.0.0.1:4322"}, allow_http=True,
)

DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]", *ALLOWED_HOSTS]
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
