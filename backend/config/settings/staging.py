from .production import *  # noqa: F403

FRONTEND_PREVIEW_ORIGINS = frontend_preview_origins()

if os.getenv("INQUIRY_STAGING_SMTP_ENABLED") == "true":
    required("INQUIRY_SMTP_HOST")
    required("INQUIRY_FROM_EMAIL")
    EMAIL_SMTP_SOCKET = os.getenv("INQUIRY_SMTP_SOCKET", "")
    if EMAIL_SMTP_SOCKET:
        EMAIL_BACKEND = "config.smtp.UnixSocketEmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
