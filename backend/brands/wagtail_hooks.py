from django.core.exceptions import PermissionDenied
from django.urls import path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import admin_views


@hooks.register("register_admin_urls")
def workspace_urls():
    return [
        path(route, admin_views.workspace_access(view), name=name)
        for route, view, name in (
            ("workspace/dashboard/<slug:listing>/", admin_views.dashboard_records, "workspace_dashboard_records"),
            ("workspace/select/", admin_views.select_brand, "workspace_select_brand"),
            ("workspace/brands/<slug:code>/", admin_views.brand_details, "workspace_brand_details"),
            ("workspace/staff/", admin_views.staff_list, "workspace_staff_list"),
            ("workspace/staff/add/", admin_views.staff_edit, "workspace_staff_add"),
            ("workspace/staff/<int:account_id>/", admin_views.staff_edit, "workspace_staff_edit"),
        )
    ]


@hooks.register("construct_main_menu")
def scope_native_menu(request, menu_items):
    menu_items.clear()
    try:
        context = admin_views.workspace_context(request)
    except PermissionDenied:
        return
    menu_items.append(MenuItem("Dashboard", reverse("workspace_home"), icon_name="home"))
    if context["can_edit_content"]:
        for key, label, icon in (
            ("pages", "Website pages", "doc-full"),
            ("services", "Services", "list-ul"),
            ("demos", "Work demos", "media"),
            ("media", "Media library", "image"),
            ("cases", "Case studies", "folder-open-inverse"),
        ):
            menu_items.append(MenuItem(label, reverse("workspace_records", args=[key]), icon_name=icon))
        menu_items.append(MenuItem("Site settings", reverse("workspace_brand_details", args=[context["workspace_brand"]]), icon_name="cog"))
    if context["can_read_inquiries"]:
        menu_items.append(MenuItem("Inquiries", reverse("workspace_inbox"), icon_name="mail"))
    if context["is_owner"]:
        menu_items.append(MenuItem("Users & access", reverse("workspace_staff_list"), icon_name="user"))


@hooks.register("construct_settings_menu")
def scope_native_settings_menu(request, menu_items):
    menu_items.clear()


@hooks.register("construct_search")
def hide_unscoped_search(request, search_areas):
    # The scoped record lists provide search for their authorized workspaces.
    search_areas.clear()
