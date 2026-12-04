from django.urls import path
from wagtail import hooks

from workspace.access import workspace_access

from apps.inquiries.admin_ui.views import detail, inbox, remove, reply


@hooks.register("register_admin_urls")
def inbox_urls():
    return [
        path("workspace/inquiries/", workspace_access(inbox), name="workspace_inbox"),
        path("workspace/inquiries/<uuid:pk>/", workspace_access(detail), name="workspace_inquiry_detail"),
        path("workspace/inquiries/<uuid:pk>/reply/", workspace_access(reply), name="workspace_inquiry_reply"),
        path("workspace/inquiries/<uuid:pk>/delete/", workspace_access(remove), name="workspace_inquiry_delete"),
    ]
