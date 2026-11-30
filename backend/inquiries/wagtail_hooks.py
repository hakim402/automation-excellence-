from django.urls import path
from wagtail import hooks

from brands.admin_views import workspace_access

from . import admin_views


@hooks.register("register_admin_urls")
def inbox_urls():
    return [
        path("workspace/inquiries/", workspace_access(admin_views.inbox), name="workspace_inbox"),
        path("workspace/inquiries/<uuid:pk>/", workspace_access(admin_views.detail), name="workspace_inquiry_detail"),
        path("workspace/inquiries/<uuid:pk>/delete/", workspace_access(admin_views.remove), name="workspace_inquiry_delete"),
    ]
