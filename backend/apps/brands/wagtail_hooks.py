from django.urls import path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from apps.brands.admin_ui.staff import staff_edit, staff_history, staff_list
from apps.content.admin_ui.views.settings import brand_details
from workspace.access import workspace_access
from workspace.dashboard import dashboard_records
from workspace.switching import select_brand


@hooks.register("register_admin_urls")
def workspace_urls():
    return [
        path(route, workspace_access(view), name=name)
        for route, view, name in (
            ("workspace/dashboard/<slug:listing>/", dashboard_records, "workspace_dashboard_records"),
            ("workspace/select/", select_brand, "workspace_select_brand"),
            ("workspace/brands/<slug:code>/", brand_details, "workspace_brand_details"),
            ("workspace/staff/", staff_list, "workspace_staff_list"),
            ("workspace/staff/add/", staff_edit, "workspace_staff_add"),
            ("workspace/staff/<int:account_id>/", staff_edit, "workspace_staff_edit"),
            ("workspace/staff/<int:account_id>/history/", staff_history, "workspace_staff_history"),
        )
    ]


@hooks.register("construct_main_menu")
def scope_native_menu(request, menu_items):
    menu_items[:] = [
        MenuItem("Dashboard", reverse("workspace_home"), name="workspace-home", icon_name="home")
    ]


@hooks.register("construct_settings_menu")
def scope_native_settings_menu(request, menu_items):
    menu_items.clear()
