from apps.brands.models import Brand
from apps.brands.permissions import can_edit
from apps.brands.registry import LANGUAGES
from apps.content.admin_ui.forms.settings import SettingsForm
from apps.content.admin_ui.views.editor import edit_record
from apps.content.admin_ui.views.records import locale_branch
from apps.content.models import BrandSettings, LocaleSettings
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from workspace.context import workspace_context
from workspace.settings_navigation import settings_tabs


@never_cache
def brand_details(request, code):
    context = workspace_context(request)
    if code not in context["workspace_roles"]:
        raise PermissionDenied
    brand = get_object_or_404(Brand.objects.select_related("site"), pk=code)
    editable = can_edit(request.user, code)
    from apps.content.models import BrandSettings

    published = BrandSettings.objects.filter(brand=brand, live=True).first()
    return render(request, "workspace/settings/brand.html", {
        **context, "brand": brand, "active_brand": code, "can_edit_brand": editable, "published": published,
        "settings_tabs": settings_tabs(code, can_edit=editable, owner=context["is_owner"]),
        "languages": [(locale, LANGUAGES[locale]) for locale in brand.definition.locales],
        "default_language": LANGUAGES[brand.definition.default_locale],
    })


@never_cache
@require_http_methods(["GET", "POST"])
def public_settings(request, code, locale=None):
    if not can_edit(request.user, code):
        raise PermissionDenied
    brand = get_object_or_404(Brand, pk=code)
    if locale is None:
        obj = BrandSettings.objects.filter(brand=brand).first() or BrandSettings(
            brand=brand, site_name=brand.definition.name, live=False,
        )
        return edit_record(request, "identity", obj, SettingsForm, f"{brand} site settings")
    if locale not in brand.definition.locales:
        raise PermissionDenied
    branch = locale_branch(brand, locale)
    obj = LocaleSettings.objects.filter(branch=branch).first() or LocaleSettings(branch=branch, live=False)
    return edit_record(request, "locale", obj, SettingsForm, f"{brand} · {LANGUAGES[locale]} settings")
