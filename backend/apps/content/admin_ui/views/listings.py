from apps.brands.models import Role
from apps.brands.registry import LANGUAGES, SITES
from apps.content.admin_ui.editorial_lists import add_case_thumbnails, case_rows, demo_rows, service_rows, with_editorial_revision
from apps.content.admin_ui.views.media import asset_delivery, media_preview
from apps.content.admin_ui.views.records import LISTS, editorial_context
from apps.content.admin_ui.website_pages import website_page_rows
from apps.content.catalog import ServiceKey
from apps.content.models import ContentPage, Demo, MediaAsset, PageKind
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import OperationalError
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from workspace.context import listing_brand, workspace_section_unavailable
from workspace.lists import choice_filter


@never_cache
@require_safe
def records(request, listing):
    if listing not in LISTS:
        raise PermissionDenied
    context = editorial_context(request)
    heading, model, page_types = LISTS[listing]
    codes = [brand.pk for brand in context["editable_brands"]]
    selected = listing_brand(request, context, codes)
    context["workspace_section"] = listing
    if selected is None:
        return workspace_section_unavailable(request, context, codes, listing, heading)
    if selected != "all":
        codes = [selected]

    locale = request.GET.get("locale", "")
    search = request.GET.get("q", "").strip()[:100]
    status = request.GET.get("status", "")
    if status == "In review":
        status = "Draft"
    allowed_locales = {code for brand_id in codes for code in SITES[brand_id].locales}
    if locale and locale not in allowed_locales:
        raise PermissionDenied

    if listing == "pages":
        return website_pages(request, context, codes, selected, locale, search, status, allowed_locales)

    if model is ContentPage:
        query = model.objects.filter(brand_id__in=codes).select_related("locale")
        if page_types:
            query = query.filter(kind__in=page_types)
        if locale and listing != "services":
            query = query.filter(locale__language_code=locale)
    elif model is Demo:
        query = model.objects.filter(branch__brand_id__in=codes).select_related("branch__page__locale")
        if locale:
            query = query.filter(branch__page__locale__language_code=locale)
    else:
        query = model.objects.filter(brand_id__in=codes)

    languages = [(code, name) for code, name in LANGUAGES.items() if code in allowed_locales]
    media_kind = request.GET.get("kind", "")
    service = request.GET.get("service", "")
    order = request.GET.get("sort", "newest")
    columns, rows, related = [], [], []
    unavailable = False
    try:
        if listing == "services":
            columns, rows, related = service_rows(with_editorial_revision(query).order_by("brand_id", "path"), languages, locale, status, search.casefold())
        elif listing == "cases":
            columns, rows, related = case_rows(with_editorial_revision(query), status, service, search.casefold())
        elif listing == "demos":
            columns, rows, related = demo_rows(with_editorial_revision(query), codes, status, media_kind, search.casefold())
        else:
            query = query.filter(title__icontains=search)
            if media_kind in MediaAsset.Kind.values:
                query = query.filter(kind=media_kind)
            elif status:
                query = query.filter(kind=dict((label, value) for value, label in MediaAsset.Kind.choices).get(status, ""))
            rows = list(query.select_related("brand").order_by(*(("title", "pk") if order == "title" else ("-created_at", "pk"))))
    except OperationalError:
        unavailable = True
    return render_editorial_list(request, context, listing, selected, codes, heading, languages, locale, search,
                                 status, media_kind, service, order, columns, rows, related, unavailable)


def render_editorial_list(request, context, listing, selected, codes, heading, languages, locale, search,
                          status, media_kind, service, order, columns, rows, related, unavailable):
    description, singular, plural, add_label = {
        "services": ("Manage the six service pages and their capabilities.", "service", "s", "Add service"),
        "demos": ("Review the images and videos that appear on service and capability pages.", "demo", "s", "Add demo"),
        "cases": ("Manage the work that appears on the website.", "case stud", "y,ies", "Add case study"),
        "media": ("Images, videos, posters, and caption files.", "file", "s", "Upload media"),
    }[listing]
    list_url = reverse("workspace_records", args=[listing], query={"brand": selected})
    filters = []
    hidden = [("brand", selected)]
    if selected == "all" and len(context["editable_brands"]) > 1:
        options = [("all", "All brands"), *((item.pk, str(item)) for item in context["editable_brands"])]
        filters.append(choice_filter("brand", "Brand", options, selected))
        hidden = []
    if listing != "media":
        filters.append(choice_filter("locale", "Language", languages, locale, "All languages"))
        hidden.append(("status", status))
    else:
        filters.append(choice_filter("sort", "Sort", [("newest", "Recently added"), ("title", "Title")], order))
        if media_kind:
            hidden.append(("kind", media_kind))
    if listing == "demos":
        filters.append(choice_filter("kind", "Media type", MediaAsset.Kind.choices[:2], media_kind, "All types"))
    if listing == "cases":
        filters.append(choice_filter("service", "Service", ServiceKey.choices, service, "All services"))
    actions = []
    for code in codes:
        for language in SITES[code].locales if listing != "media" else (None,):
            label = (f"{SITES[code].name} · " if len(codes) > 1 and language else "") + (LANGUAGES[language] if language else SITES[code].name)
            kind = {"demos": "demo", "media": "media"}.get(listing, "page")
            query = {"page_type": "service" if listing == "services" else "caseStudy"} if kind == "page" else None
            route = "workspace_add_translation" if language else "workspace_add"
            args = [kind, code, language] if language else [kind, code]
            actions.append((label, reverse(route, args=args, query=query)))
    page = Paginator(rows, 20 if listing != "media" else 18).get_page(request.GET.get("page"))
    selected_demo = next((row for row in page if str(row["id"]) == request.GET.get("demo")), None) if listing == "demos" else None
    selected_service = next((row for row in page if str(row["id"]) == request.GET.get("service_record")), None) if listing == "services" else None
    selected_case = None
    if listing == "cases":
        add_case_thumbnails(page.object_list)
        selected_case = next((row for row in page if str(row["id"]) == request.GET.get("case")), None)
    selected_media = None
    if listing == "media":
        for asset in page.object_list:
            asset.available = bool(asset_delivery(asset))
            if str(asset.pk) == request.GET.get("asset"):
                selected_media = media_preview(asset)
        tabs = [("", "All files"), ("image", "Images"), ("video", "Videos"), ("captions", "Caption files")]
    else:
        tab_label = "All case studies" if listing == "cases" else f"All {singular}s"
        tabs = [("", tab_label), ("Published", "Published"), ("Draft", "Draft")]
    record_actions = []
    record_action_label = ""
    if listing == "services":
        record_action_label = "Reorder services"
        record_actions = [(f'{item["brand"]} · {item["language"]}', item["reorder"]) for item in related if item.get("reorder")]
    elif listing == "cases":
        record_action_label = "Edit Work page"
        record_actions = [(f'{item["brand"]} · {item["note"]}', item["url"]) for item in related]
    return render(request, "workspace/editor/list.html", {
        **context, "active_brand": selected, "heading": heading, "description": description, "listing": listing,
        "rows": page, "page_obj": page, "record_label": singular, "record_plural": plural, "selection": selected,
        "primary_column": {"services": "Service", "cases": "Case study", "demos": "Demo"}.get(listing),
        "publishing_brands": [code for code in codes if Role.PUBLISHER in context["workspace_roles"][code]],
        "columns": columns, "related": related, "selected_service": selected_service, "selected_demo": selected_demo, "selected_case": selected_case, "selected_media": selected_media, "list_url": list_url,
        "filter_controls": filters, "hidden_filters": hidden, "search": search, "search_label": "Search media" if listing == "media" else f"Search {heading.lower()}",
        "tabs": tabs, "tab_param": "kind" if listing == "media" else "status", "tab_active": media_kind if listing == "media" else status,
        "upload_brands": [brand for brand in context["editable_brands"] if brand.pk in codes] if listing == "media" else [],
        "add_label": add_label, "add_actions": actions, "unavailable": unavailable,
        "record_action_label": record_action_label, "record_actions": record_actions,
        "filters_active": bool(search or locale or status or media_kind or service),
    }, status=503 if unavailable else 200)


def website_pages(request, context, codes, selected, locale, search, status, allowed_locales):
    brands = [brand for brand in context["editable_brands"] if brand.pk in codes]
    page_type = request.GET.get("kind", "")
    missing_only = request.GET.get("view") == "missing"
    active_tab = "missing" if missing_only else {"Published": "published", "Draft": "draft"}.get(status, "all")
    tabs = [
        ("all", "All pages", None, None), ("published", "Published", "Published", None),
        ("draft", "Draft", "Draft", None),
    ]
    if len(allowed_locales) > 1:
        tabs.append(("missing", "Missing translations", None, "missing"))
    unavailable = False
    try:
        rows = website_page_rows(brands, locale, search, status, missing_only)
    except OperationalError:
        rows = []
        unavailable = True
    if page_type:
        rows = [row for row in rows if row["page_type"] == page_type]
    page = Paginator(rows, 20).get_page(request.GET.get("page"))
    list_url = reverse("workspace_records", args=["pages"])
    clear_url = reverse("workspace_records", args=["pages"], query={"brand": selected}) if "brand" in request.GET else list_url
    show_brand_filter = len(context["editable_brands"]) > 1 and (
        context["active_brand"] == "all" or selected != context["active_brand"]
    )
    languages = [(code, label) for code, label in LANGUAGES.items() if code in allowed_locales]
    filters = [choice_filter("kind", "Page type", PageKind.choices, page_type, "All page types")]
    if len(languages) > 1:
        filters.append(choice_filter("locale", "Language", languages, locale, "All languages"))
    if missing_only:
        filters.append(choice_filter("status", "Translation status", [("Draft", "Draft"), ("Missing", "Missing")],
                                     status, "All translation statuses"))
    hidden_filters = [("view", "missing")] if missing_only else []
    if locale and len(languages) == 1:
        hidden_filters.append(("locale", locale))
    if status and not missing_only:
        hidden_filters.append(("status", status))
    if show_brand_filter:
        choices = [("all", "All brands"), *((brand.pk, str(brand)) for brand in context["editable_brands"])]
        filters.insert(0, choice_filter("brand", "Brand", choices, selected))
    else:
        hidden_filters.append(("brand", selected))
    return render(request, "workspace/pages/index.html", {
        **context, "active_brand": selected, "selection": selected, "creation_brands": brands,
        "list_url": list_url, "clear_url": clear_url, "filter_controls": filters, "hidden_filters": hidden_filters,
        "search": search, "publishing_brands": [code for code in codes if Role.PUBLISHER in context["workspace_roles"][code]],
        "languages": languages, "missing_only": missing_only,
        "tabs": tabs, "active_tab": active_tab, "page_obj": page, "unavailable": unavailable,
        "filters_active": bool(search or locale or status or page_type),
    }, status=503 if unavailable else 200)
