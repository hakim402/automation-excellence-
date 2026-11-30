from .production import *  # noqa: F403

FRONTEND_PREVIEW_ORIGINS = frontend_preview_origins()

if os.getenv("INQUIRY_STAGING_SMTP_ENABLED") == "true":
    required("INQUIRY_SMTP_HOST")
    required("INQUIRY_FROM_EMAIL")
else:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
