from .production import *  # noqa: F403

required("BACKEND_MEDIA_ROOT")
FRONTEND_PREVIEW_ORIGINS = frontend_preview_origins()
RECOVERY_MODE = True
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
OPS_ALERT_URL = ""
PRIVATE_MEDIA_ACCEL_PREFIX = ""
