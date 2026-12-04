from functools import partial

from django.urls import path
from wagtail import hooks

from workspace.access import workspace_access

from apps.brands.admin_ui.recipients import recipients
from apps.content.admin_ui.views.actions import editorial_action, editorial_delete
from apps.content.admin_ui.views.editor import add_record, editor, editorial_history
from apps.content.admin_ui.views.listings import records
from apps.content.admin_ui.views.media import asset, edit_asset, upload_asset
from apps.content.admin_ui.views.settings import public_settings
from apps.content.admin_ui.views.previews import create_preview


@hooks.register("register_admin_urls")
def editorial_urls():
    return [path(route, workspace_access(view), name=name) for route, view, name in (
        ("workspace/preview/<int:revision_id>/", create_preview, "workspace_preview"),
        ("workspace/lists/<slug:listing>/", records, "workspace_records"),
        ("workspace/add/<slug:kind>/<slug:code>/", add_record, "workspace_add"),
        ("workspace/add/<slug:kind>/<slug:code>/<slug:locale>/", add_record, "workspace_add_translation"),
        ("workspace/edit/<slug:kind>/<int:record_id>/", editor, "workspace_editor"),
        ("workspace/edit/page/<int:record_id>/history/", editorial_history, "workspace_page_history"),
        ("workspace/edit/demo/<int:record_id>/history/", partial(editorial_history, kind="demo"), "workspace_demo_history"),
        ("workspace/edit/identity/<int:record_id>/history/", partial(editorial_history, kind="identity"), "workspace_identity_history"),
        ("workspace/edit/locale/<int:record_id>/history/", partial(editorial_history, kind="locale"), "workspace_locale_history"),
        ("workspace/edit/<slug:kind>/<int:record_id>/<slug:action>/", editorial_action, "workspace_editorial_action"),
        ("workspace/delete/<slug:kind>/<int:record_id>/", editorial_delete, "workspace_editorial_delete"),
        ("workspace/assets/upload/<slug:code>/", upload_asset, "workspace_upload_asset"),
        ("workspace/assets/<int:record_id>/", asset, "workspace_asset"),
        ("workspace/assets/<int:record_id>/edit/", edit_asset, "workspace_edit_asset"),
        ("workspace/settings/<slug:code>/", public_settings, "workspace_public_settings"),
        ("workspace/settings/<slug:code>/recipients/", recipients, "workspace_recipients"),
        ("workspace/settings/<slug:code>/<slug:locale>/", public_settings, "workspace_locale_settings"),
    )]
