from apps.brands.models import Brand, LocaleBranch
from apps.brands.permissions import EDITOR_ROLES
from apps.brands.registry import LANGUAGES, SITES
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings, MediaAsset, PageKind
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.urls import reverse
from workspace.context import workspace_context
from workspace.settings_navigation import locale_settings_url


LISTS = {
    "pages": ("Website Pages", ContentPage, ()),
    "services": ("Services", ContentPage, (PageKind.SERVICES, PageKind.SERVICE, PageKind.CAPABILITY)),
    "cases": ("Case Studies", ContentPage, (PageKind.WORK, PageKind.CASE_STUDY)),
    "demos": ("Work Demos", Demo, ()),
    "media": ("Media Library", MediaAsset, ()),
}


KINDS = {"page": ContentPage, "demo": Demo, "identity": BrandSettings, "locale": LocaleSettings}


PAGE_LISTINGS = {page_kind: listing for listing in ("services", "cases") for page_kind in LISTS[listing][2]}


def editorial_context(request):
    context = workspace_context(request)
    editable = [code for code, roles in context["workspace_roles"].items() if EDITOR_ROLES & roles]
    if not editable:
        raise PermissionDenied
    context["editable_brands"] = [Brand.objects.get(pk=code) for code in editable]
    return context


def locale_branch(brand, locale):
    if locale not in brand.definition.locales:
        raise PermissionDenied
    return get_object_or_404(LocaleBranch.objects.select_related("page__locale", "brand"), brand=brand,
                             page__locale__language_code=locale)


def label_locale(record):
    if isinstance(record, (ContentPage, Demo)):
        return LANGUAGES[record.locale_code]
    if isinstance(record, LocaleSettings):
        return LANGUAGES[record.branch.page.locale.language_code]
    return ", ".join(LANGUAGES[code] for code in SITES[record.brand_id].locales)


def editor_url(kind, record, *, section=None):
    if kind == "identity":
        return reverse("workspace_brand_details", args=[record.brand_id])
    if kind == "locale":
        return locale_settings_url(record.brand_id, record.branch.page.locale.language_code,
                                   "seo" if section == "seo" else "navigation")
    return reverse("workspace_editor", args=[kind, record.pk])


def record_for(kind, record_id):
    model = KINDS.get(kind)
    if not model:
        raise PermissionDenied
    return get_object_or_404(model, pk=record_id)


def record_listing(kind, record):
    if isinstance(record, ContentPage):
        return PAGE_LISTINGS.get(record.kind, "pages")
    return {"demo": "demos", "media": "media"}.get(kind, "")


def website_pages_return_url(query):
    filters = query.copy()
    filters.pop("source", None)
    return reverse("workspace_records", args=["pages"], query=filters)


def record_list_url(record, listing):
    if listing:
        return reverse("workspace_records", args=[listing], query={"brand": record.brand_id})
    return reverse("workspace_brand_details", args=[record.brand_id])


def media_library_return_url(query, brand_id):
    if query.get("source") != "media":
        return reverse("workspace_records", args=["media"], query={"brand": brand_id})
    filters = [(key, query[key]) for key in ("brand", "kind", "status", "q", "sort", "page") if key in query]
    return reverse("workspace_records", args=["media"], query=filters)
