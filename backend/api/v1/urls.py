from django.urls import path

from .content import get_page, get_site, get_sitemap
from .inquiries import receive
from .media import get_media
from .preview import get_preview

app_name = "api_v1"
urlpatterns = [
    path("page/", get_page, name="page"),
    path("site/", get_site, name="site"),
    path("sitemap/", get_sitemap, name="sitemap"),
    path("preview/", get_preview, name="preview"),
    path("inquiries/", receive, name="inquiry"),
    path("media/<str:reference>/", get_media, name="media"),
]
