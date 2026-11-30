from django.urls import include, path
from wagtail.admin import urls as wagtailadmin_urls

from .views import health, readiness

urlpatterns = [
    path("healthz/", health, name="health"),
    path("readyz/", readiness, name="readiness"),
    path("admin/", include("brands.entry_urls")),
    path("admin/", include(wagtailadmin_urls)),
    path("api/v1/", include("api.v1.urls")),
]
