from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import OperationalError, transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from wagtail.admin import messages
from wagtail.models import Page

from api.v1.media import send_media
from brands.admin_views import listing_brand, workspace_context, workspace_section_unavailable
from brands.list_ui import choice_filter
from brands.models import Brand, LocaleBranch, NotificationRecipient
from brands.permissions import EDITOR_ROLES, can_edit, can_publish, eligible_inquiry_users, require_owner
from brands.registry import LANGUAGES, SITES
from brands.settings_ui import settings_tabs

from .admin_forms import CreatePageForm, DemoForm, MediaTitleForm, PageEditorForm, SettingsForm, UploadForm
from .catalog import ServiceKey
from .deletion import confirmation_token, delete_record, records_to_delete
from .editorial_lists import case_rows, demo_rows, live_note, page_state, service_rows, with_editorial_revision
from .media import Delivery, create_asset
from .models import BrandSettings, ContentPage, Demo, LocaleSettings, MediaAsset, PageKind, PendingMediaDeletion
from .pages import canonical_path, create_page
from .publishing import history, publish, restore, save_draft, unpublish
from .website_pages import translation_create_url, website_page_rows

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


def editor_url(kind, record):
    if kind == "identity":
        return reverse("workspace_public_settings", args=[record.brand_id])
    if kind == "locale":
        return reverse("workspace_locale_settings", args=[record.brand_id, record.branch.page.locale.language_code])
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


def record_list_url(record, listing):
    if listing:
        return reverse("workspace_records", args=[listing], query={"brand": record.brand_id})
    return reverse("workspace_brand_details", args=[record.brand_id])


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
            rows = list(query.order_by(*(("title", "pk") if order == "title" else ("-created_at", "pk"))))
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
        filters.append(choice_filter("status", "Status", [(label, label) for label in ("Published", "Draft")], status, "All statuses"))
    else:
        filters.append(choice_filter("sort", "Sort", [("newest", "Recently added"), ("title", "Title")], order))
        if media_kind:
            hidden.append(("kind", media_kind))
    if listing == "demos":
        filters.append(choice_filter("kind", "Media type", MediaAsset.Kind.choices[:2], media_kind, "All media types"))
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
    selected_demo = next((row for row in page if str(row["id"]) == request.GET.get("demo")), page.object_list[0] if page.object_list else None) if listing == "demos" else None
    if listing == "media":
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
    return render(request, "workspace/editor_list.html", {
        **context, "active_brand": selected, "heading": heading, "description": description, "listing": listing,
        "rows": page, "page_obj": page, "record_label": singular, "record_plural": plural, "selection": selected,
        "primary_column": {"services": "Service", "cases": "Case study", "demos": "Demo"}.get(listing),
        "columns": columns, "related": related, "selected_demo": selected_demo, "list_url": list_url,
        "filter_controls": filters, "hidden_filters": hidden, "search": search, "search_label": "Search media" if listing == "media" else f"Search {heading.lower()}",
        "tabs": tabs, "tab_param": "kind" if listing == "media" else "status", "tab_active": media_kind if listing == "media" else status,
        "add_label": add_label, "add_actions": actions, "unavailable": unavailable,
        "record_action_label": record_action_label, "record_actions": record_actions,
        "filters_active": bool(search or locale or status or media_kind or service),
    }, status=503 if unavailable else 200)


def website_pages(request, context, codes, selected, locale, search, status, allowed_locales):
    brands = [brand for brand in context["editable_brands"] if brand.pk in codes]
    missing_only = request.GET.get("view") == "missing"
    active_tab = "missing" if missing_only else {"Published": "published", "Draft": "draft"}.get(status, "all")
    tabs = [
        ("all", "All pages", None, None), ("published", "Published", "Published", None),
        ("draft", "Draft", "Draft", None), ("missing", "Missing translations", None, "missing"),
    ]
    unavailable = False
    try:
        rows = website_page_rows(brands, locale, search, status, missing_only)
    except OperationalError:
        rows = []
        unavailable = True
    page = Paginator(rows, 20).get_page(request.GET.get("page"))
    list_url = reverse("workspace_records", args=["pages"])
    clear_url = reverse("workspace_records", args=["pages"], query={"brand": selected}) if "brand" in request.GET else list_url
    show_brand_filter = len(context["editable_brands"]) > 1 and (
        context["active_brand"] == "all" or selected != context["active_brand"]
    )
    languages = [(code, label) for code, label in LANGUAGES.items() if code in allowed_locales]
    filters = [choice_filter("locale", "Language", languages, locale, "All languages"),
               choice_filter("status", "Status", [(name, name) for name in ("Published", "Draft", "Missing")],
                             status, "All statuses")]
    hidden_filters = [("view", "missing")] if missing_only else []
    if show_brand_filter:
        choices = [("all", "All brands"), *((brand.pk, str(brand)) for brand in context["editable_brands"])]
        filters.insert(0, choice_filter("brand", "Brand", choices, selected))
    else:
        hidden_filters.append(("brand", selected))
    return render(request, "workspace/website_pages.html", {
        **context, "active_brand": selected, "selection": selected, "creation_brands": brands,
        "list_url": list_url, "clear_url": clear_url, "filter_controls": filters, "hidden_filters": hidden_filters,
        "search": search, "status_filter": status,
        "languages": languages, "missing_only": missing_only,
        "tabs": tabs, "active_tab": active_tab, "page_obj": page, "unavailable": unavailable,
        "filters_active": bool(search or locale or status),
    }, status=503 if unavailable else 200)


@never_cache
@require_http_methods(["GET", "POST"])
def add_record(request, kind, code, locale=None):
    context = editorial_context(request)
    if not can_edit(request.user, code):
        raise PermissionDenied
    brand = get_object_or_404(Brand, pk=code)
    branch = locale_branch(brand, locale or brand.definition.default_locale) if kind in {"page", "demo"} else None
    data = request.POST if request.method == "POST" else None
    if kind == "page":
        initial = {}
        source = None
        translating = locale is not None and "translation" in request.GET
        preferred_kind = request.GET.get("page_type")
        if "capability_of" in request.GET:
            preferred_kind = PageKind.CAPABILITY
        if translating:
            try:
                source_id = forms.IntegerField(min_value=1, max_value=2**63 - 1).clean(request.GET["translation"])
            except ValidationError as error:
                raise Http404("Translation source not found.") from error
            source = get_object_or_404(ContentPage.objects.filter(brand=brand).exclude(locale_id=branch.page.locale_id),
                                       pk=source_id)
            target_pages = ContentPage.objects.filter(brand=brand, locale_id=branch.page.locale_id)
            counterpart = target_pages.filter(translation_key=source.translation_key).first()
            if counterpart and data is None:
                return redirect(editor_url("page", counterpart))
            parent_id = branch.page_id
            if source.kind != PageKind.HOME:
                parent = get_object_or_404(target_pages, translation_key=source.get_parent().translation_key)
                parent_id = parent.pk
            initial = {"translation": source.pk, "parent": parent_id, "kind": source.kind, "title": source.title,
                       "slug": source.slug, "service_key": source.service_key}
        elif data is None and locale and "capability_of" in request.GET:
            try:
                service_id = forms.IntegerField(min_value=1, max_value=2**63 - 1).clean(request.GET["capability_of"])
            except ValidationError as error:
                raise Http404("Service not found.") from error
            service = get_object_or_404(ContentPage, pk=service_id, brand=brand, locale=branch.page.locale,
                                        kind=PageKind.SERVICE)
            initial = {"parent": service.pk, "kind": PageKind.CAPABILITY, "service_key": service.service_key}
        elif data is None and preferred_kind in (PageKind.SERVICE, PageKind.CASE_STUDY):
            parent_kind = PageKind.SERVICES if preferred_kind == PageKind.SERVICE else PageKind.WORK
            parent = ContentPage.objects.filter(brand=brand, locale=branch.page.locale, kind=parent_kind).first()
            initial = {"kind": preferred_kind}
            if parent:
                initial["parent"] = parent.pk
        form = CreatePageForm(data, branch=branch, source=source, initial=initial)
        contextual_heading = {PageKind.CAPABILITY: "Add capability", PageKind.SERVICE: "Add service", PageKind.CASE_STUDY: "Add case study"}
        heading = "Create translation" if translating else contextual_heading.get(preferred_kind, "Add page")
        listing, submit_label = PAGE_LISTINGS.get(preferred_kind, "pages"), "Create draft"
    elif kind == "demo":
        form = forms.Form(data)
        form.fields["title"] = forms.CharField(max_length=180)
        heading = "Add work demo"
        listing, submit_label = "demos", "Create draft"
    elif kind == "media":
        form = UploadForm(data, request.FILES if data is not None else None)
        heading = "Upload media"
        listing, submit_label = "media", "Upload media"
    else:
        raise PermissionDenied

    if data is not None and form.is_valid():
        try:
            with transaction.atomic():
                fields = form.cleaned_data
                if kind == "page":
                    parent = Page.objects.get(pk=fields["parent"])
                    page = create_page(actor=request.user, parent=parent, **{
                        name: fields[name] for name in ("kind", "title", "slug", "service_key", "translation")
                    })
                    return redirect(editor_url(kind, page))
                if kind == "demo":
                    demo = Demo.objects.create(branch=branch, title=fields["title"], live=False)
                    save_draft(demo, request.user, {})
                    return redirect(editor_url(kind, demo))
                create_asset(request.user, brand, fields["title"], fields["file"])
                return redirect(reverse("workspace_records", args=["media"], query={"brand": code}))
        except ValidationError as error:
            form.add_error(None, forms.ValidationError(error.messages))
    form.label_suffix = ""
    return render(request, "workspace/editor_create.html", {
        **context, "form": form, "heading": heading, "active_brand": brand.pk, "brand": brand,
        "language": LANGUAGES[branch.page.locale.language_code] if branch else "", "upload": kind == "media",
        "list_label": LISTS[listing][0],
        "return_url": reverse("workspace_records", args=[listing], query={"brand": brand.pk}),
        "submit_label": submit_label, "creation_kind": kind, "workspace_nav_listing": listing,
    })


@never_cache
@require_POST
def upload_asset(request, code):
    if not can_edit(request.user, code):
        raise PermissionDenied
    brand = get_object_or_404(Brand, pk=code)
    form = UploadForm(request.POST, request.FILES)
    kinds = set(request.POST.get("kinds", "").split())
    if not kinds or not kinds.issubset(MediaAsset.Kind.values):
        return JsonResponse({"error": "Choose an allowed media type."}, status=400)
    if not form.is_valid():
        return JsonResponse({"error": " ".join(error for errors in form.errors.values() for error in errors)}, status=400)
    try:
        asset = create_asset(request.user, brand, form.cleaned_data["title"], form.cleaned_data["file"], kinds=kinds)
    except ValidationError as error:
        return JsonResponse({"error": " ".join(error.messages)}, status=400)
    return JsonResponse({
        "id": asset.pk, "title": asset.title, "kind": asset.kind,
        "preview": reverse("workspace_asset", args=[asset.pk]),
    }, status=201)


def edit_record(request, kind, obj, form_type, heading):
    context = editorial_context(request)
    if not can_edit(request.user, obj.brand_id):
        raise PermissionDenied
    publishing = request.method == "POST" and request.POST.get("intent") == "publish"
    publisher = can_publish(request.user, obj.brand_id)
    if publishing and not publisher:
        raise PermissionDenied
    form = form_type(
        request.POST if request.method == "POST" else None, record=obj,
        draft=obj.get_latest_revision_as_object() if obj.pk else obj,
    )
    if request.method == "POST" and form.is_valid():
        video_demos = {}
        saved = obj
        try:
            with transaction.atomic():
                if obj.pk is None:
                    Brand.objects.select_for_update().get(pk=obj.brand_id)
                    model = type(obj)
                    key = {"brand": obj.brand} if kind == "identity" else {"branch": obj.branch}
                    defaults = {"live": False}
                    if kind == "identity":
                        defaults["site_name"] = obj.site_name
                    saved, _ = model.objects.get_or_create(**key, defaults=defaults)
                changes = form.changes()
                if isinstance(form, PageEditorForm):
                    for slot, video in form.video_uploads():
                        if video.pk not in video_demos:
                            branch = locale_branch(obj.brand, obj.locale_code)
                            demo = Demo.objects.create(branch=branch, title=video.title, live=False)
                            save_draft(demo, request.user, {"media_items": [{"assetId": video.pk}]})
                            video_demos[video.pk] = demo
                        changes["media_slots"][slot] = [video_demos[video.pk].pk]
                revision = save_draft(saved, request.user, changes, expected_revision=form.cleaned_data["revision"])
                if publishing:
                    if video_demos:
                        raise ValidationError("Save the page as a draft first, then publish the linked Work Demos.")
                    publish(saved, request.user, expected_revision=revision.pk)
        except ValidationError as error:
            form.add_error(None, forms.ValidationError(error.messages))
        else:
            if video_demos:
                buttons = [messages.button(editor_url("demo", demo), f"Open Work Demo: {demo.title}")
                           for demo in video_demos.values()]
                messages.success(request, "Service draft saved. Add captions and publish the Work Demos before publishing the service.",
                                 buttons=buttons)
            else:
                messages.success(request, "Published." if publishing else "Draft saved.")
            return redirect(editor_url(kind, saved))

    record_history = history(obj).select_related("actor").order_by("-pk")[:12] if obj.pk else []
    translations = []
    preview_pages = []
    rich_text_links = []
    listing = record_listing(kind, obj)
    capability_url = ""
    if isinstance(obj, ContentPage):
        if "body" in form.fields:
            candidates = ContentPage.objects.filter(brand_id=obj.brand_id, locale_id=obj.locale_id).select_related("locale")
            rich_text_links = [(page.pk, page.draft_title, canonical_path(page)) for page in candidates.order_by("draft_title", "pk")]
        counterparts = {
            page.locale_code: page for page in with_editorial_revision(ContentPage.objects.filter(
                brand_id=obj.brand_id, translation_key=obj.translation_key,
            ).select_related("locale"))
        }
        parent_locales = set(SITES[obj.brand_id].locales)
        if obj.kind != PageKind.HOME:
            parent_locales = set(ContentPage.objects.filter(brand_id=obj.brand_id,
                translation_key=obj.get_parent().translation_key).values_list("locale__language_code", flat=True))
        for code in SITES[obj.brand_id].locales:
            counterpart = counterparts.get(code)
            if counterpart:
                translation_status = page_state(counterpart)
                url = editor_url("page", counterpart)
            else:
                translation_status = "Missing"
                url = translation_create_url(obj, code) if code in parent_locales else ""
            translations.append({"name": LANGUAGES[code], "status": translation_status, "url": url,
                                 "current": code == obj.locale_code})
        if obj.kind == PageKind.SERVICE:
            capability_url = reverse("workspace_add_translation", args=["page", obj.brand_id, obj.locale_code],
                                     query={"capability_of": obj.pk})
    elif isinstance(obj, Demo):
        candidates = ContentPage.objects.filter(brand_id=obj.brand_id, locale_id=obj.branch.page.locale_id).order_by("title")
        for candidate in candidates:
            draft = candidate.get_latest_revision_as_object()
            if any(obj.pk in ids for ids in draft.media_slots.values()):
                preview_pages.append(candidate)
    status = page_state(obj)
    is_settings = kind in ("identity", "locale")
    section = "site" if kind == "identity" else "seo" if request.GET.get("section") == "seo" else "navigation"
    return render(request, "workspace/editor_form.html", {
        **context, "form": form, "obj": obj, "kind": kind, "heading": heading, "active_brand": obj.brand_id,
        "website": SITES[obj.brand_id].hostname, "language": label_locale(obj), "events": record_history,
        "status": status, "live_note": live_note(obj, status), "brand_name": SITES[obj.brand_id].name,
        "publisher": publisher, "translations": translations,
        "preview_pages": preview_pages, "rich_text_links": rich_text_links, "capability_url": capability_url, "workspace_nav_listing": listing,
        "list_label": LISTS[listing][0] if listing else "Settings",
        "return_url": record_list_url(obj, listing),
        "settings_tabs": settings_tabs(obj.brand_id, can_edit=True, owner=context["is_owner"], active=section,
                                       locale=obj.branch.page.locale.language_code if kind == "locale" else None) if is_settings else None,
        "workspace_nav_route": "workspace_brand_details" if is_settings else None,
        "default_language": LANGUAGES[SITES[obj.brand_id].default_locale] if kind == "identity" else None,
        "enabled_languages": [LANGUAGES[code] for code in SITES[obj.brand_id].locales] if kind == "identity" else [],
    })


@never_cache
@require_http_methods(["GET", "POST"])
def editor(request, kind, record_id):
    if kind not in {"page", "demo"}:
        raise PermissionDenied
    obj = record_for(kind, record_id)
    form_type = PageEditorForm if kind == "page" else DemoForm
    return edit_record(request, kind, obj, form_type, obj.draft_title if kind == "page" else obj.title)


def media_for_editor(actor, record_id):
    obj = get_object_or_404(MediaAsset.objects.select_related("brand"), pk=record_id)
    if not can_edit(actor, obj.brand_id):
        raise PermissionDenied
    return obj


@never_cache
@require_safe
def asset(request, record_id):
    obj = media_for_editor(request.user, record_id)
    if obj.rendition:
        return send_media(request, Delivery(obj.rendition, "image/webp"))
    return send_media(request, Delivery(obj.original, obj.content_type))


@never_cache
@require_http_methods(["GET", "POST"])
def edit_asset(request, record_id):
    obj = media_for_editor(request.user, record_id)
    destination = record_list_url(obj, "media")
    form = MediaTitleForm(request.POST if request.method == "POST" else None,
                          initial={"title": obj.title}, label_suffix="")
    form.fields["title"].widget.attrs["autofocus"] = True
    if request.method == "POST" and form.is_valid():
        if not MediaAsset.objects.filter(pk=obj.pk, brand_id=obj.brand_id).update(title=form.cleaned_data["title"]):
            raise Http404
        messages.success(request, "Media title saved.")
        return redirect(destination)
    return render(request, "workspace/media_edit.html", {
        **workspace_context(request), "active_brand": obj.brand_id, "workspace_nav_listing": "media",
        "asset": obj, "form": form, "return_url": destination,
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


@never_cache
@require_POST
def editorial_action(request, kind, record_id, action):
    obj = record_for(kind, record_id)
    try:
        if action == "restore":
            raw_id = request.POST.get("revision", "")
            revision = int(raw_id) if raw_id.isascii() and raw_id.isdecimal() and len(raw_id) <= 19 else None
            restore(obj, request.user, revision)
        elif action == "unpublish":
            unpublish(obj, request.user)
        else:
            raise Http404
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Publication state updated.")
    return redirect(editor_url(kind, obj))


@never_cache
@require_http_methods(["GET", "POST"])
def editorial_delete(request, kind, record_id):
    require_owner(request.user)
    obj = get_object_or_404(MediaAsset, pk=record_id) if kind == "media" else record_for(kind, record_id)
    listing = record_listing(kind, obj)
    destination = record_list_url(obj, listing)
    error_message = ""
    if request.method == "POST":
        try:
            pending = delete_record(obj, request.user, request.POST.get("confirmation", ""))
        except ValidationError as error:
            error_message = " ".join(error.messages)
        else:
            if pending and PendingMediaDeletion.objects.filter(pk=pending.pk).exists():
                messages.warning(request, "Record deleted. Private file cleanup is still pending.")
            else:
                messages.success(request, "Permanently deleted.")
            return redirect(destination)

    try:
        records = records_to_delete(obj)
    except ValidationError as error:
        records = []
        error_message = " ".join(error.messages)
    return render(request, "workspace/editor_delete.html", {
        **workspace_context(request), "active_brand": obj.brand_id, "workspace_nav_listing": listing,
        "brand_name": SITES[obj.brand_id].name, "language": label_locale(obj), "kind": kind,
        "record_title": obj.draft_title if isinstance(obj, ContentPage) else str(obj),
        "children": records[1:], "confirmation": confirmation_token(records) if records else "",
        "back": destination if kind == "media" else editor_url(kind, obj), "error": error_message,
    }, status=409 if error_message else 200)


@never_cache
@require_http_methods(["GET", "POST"])
def recipients(request, code):
    require_owner(request.user)
    context = workspace_context(request)
    brand = get_object_or_404(Brand, pk=code)
    form = forms.Form(request.POST if request.method == "POST" else None, label_suffix="")
    form.fields["recipients"] = forms.ModelMultipleChoiceField(
        queryset=eligible_inquiry_users(code).exclude(email="").order_by("email"),
        initial=brand.notification_recipients.values_list("user_id", flat=True), required=False,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            Brand.objects.select_for_update().get(pk=code)
            selected = set(form.cleaned_data["recipients"].values_list("pk", flat=True))
            current = set(brand.notification_recipients.values_list("user_id", flat=True))
            brand.notification_recipients.filter(user_id__in=current - selected).delete()
            NotificationRecipient.objects.bulk_create([
                NotificationRecipient(brand=brand, user_id=pk) for pk in selected - current
            ])
        messages.success(request, "Notification recipients saved.")
        return redirect("workspace_recipients", code=code)
    return render(request, "workspace/editor_create.html", {
        **context, "form": form, "heading": "Inquiry notification recipients",
        "brand": brand, "active_brand": brand.pk, "details_label": "Inquiry notification recipients",
        "submit_label": "Save recipients", "list_label": "Settings",
        "return_url": reverse("workspace_brand_details", args=[brand.pk]), "workspace_nav_route": "workspace_brand_details",
        "settings_tabs": settings_tabs(brand.pk, can_edit=True, owner=True, active="notifications"),
    })
