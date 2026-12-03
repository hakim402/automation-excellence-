from django.urls import path

from .admin_views import home

urlpatterns = [path("", home, name="workspace_home")]
