from django.urls import path
from wagtail import hooks

from brands.admin_views import workspace_access

from . import admin_views
from .admin_previews import create_preview


@hooks.register("register_admin_urls")
def editorial_urls():
    return [path(route, workspace_access(view), name=name) for route, view, name in (
        ("workspace/preview/<int:revision_id>/", create_preview, "workspace_preview"),
        ("workspace/lists/<slug:listing>/", admin_views.records, "workspace_records"),
        ("workspace/add/<slug:kind>/<slug:code>/", admin_views.add_record, "workspace_add"),
        ("workspace/add/<slug:kind>/<slug:code>/<slug:locale>/", admin_views.add_record, "workspace_add_translation"),
        ("workspace/edit/<slug:kind>/<int:record_id>/", admin_views.editor, "workspace_editor"),
        ("workspace/edit/<slug:kind>/<int:record_id>/<slug:action>/", admin_views.editorial_action, "workspace_editorial_action"),
        ("workspace/delete/<slug:kind>/<int:record_id>/", admin_views.editorial_delete, "workspace_editorial_delete"),
        ("workspace/assets/upload/<slug:code>/", admin_views.upload_asset, "workspace_upload_asset"),
        ("workspace/assets/<int:record_id>/", admin_views.asset, "workspace_asset"),
        ("workspace/assets/<int:record_id>/edit/", admin_views.edit_asset, "workspace_edit_asset"),
        ("workspace/settings/<slug:code>/", admin_views.public_settings, "workspace_public_settings"),
        ("workspace/settings/<slug:code>/recipients/", admin_views.recipients, "workspace_recipients"),
        ("workspace/settings/<slug:code>/<slug:locale>/", admin_views.public_settings, "workspace_locale_settings"),
    )]
