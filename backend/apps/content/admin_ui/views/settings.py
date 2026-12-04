from apps.brands.models import Brand
from apps.brands.permissions import can_edit
from apps.content.admin_ui.forms.settings import SettingsForm
from apps.content.admin_ui.views.editor import edit_record
from apps.content.admin_ui.views.records import locale_branch
from apps.content.models import BrandSettings, LocaleSettings
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from workspace.context import workspace_context
from workspace.settings_navigation import settings_header, settings_tabs


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def brand_details(request, code):
    context = workspace_context(request)
    if code not in context["workspace_roles"]:
        raise PermissionDenied
    if can_edit(request.user, code):
        return public_settings(request, code)
    if request.method == "POST":
        raise PermissionDenied
    brand = get_object_or_404(Brand, pk=code)
    published = BrandSettings.objects.filter(brand=brand, live=True).first()
    return render(request, "workspace/settings/brand.html", {
        **context, **settings_header(code), "brand": brand, "active_brand": code, "published": published,
        "heading": "Site settings", "settings_tabs": settings_tabs(code, owner=context["is_owner"]),
    })


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def public_settings(request, code, locale=None):
    if not can_edit(request.user, code):
        raise PermissionDenied
    brand = get_object_or_404(Brand, pk=code)
    if locale is None:
        obj = BrandSettings.objects.filter(brand=brand).first() or BrandSettings(
            brand=brand, site_name=brand.definition.name, live=False,
        )
        return edit_record(request, "identity", obj, SettingsForm, "Site settings")
    if locale not in brand.definition.locales:
        raise PermissionDenied
    branch = locale_branch(brand, locale)
    obj = LocaleSettings.objects.filter(branch=branch).first() or LocaleSettings(branch=branch, live=False)
    section = "seo" if request.GET.get("section") == "seo" else "navigation"
    heading = "SEO defaults" if section == "seo" else "Navigation"
    return edit_record(request, "locale", obj, SettingsForm, heading, section=section)
