from apps.brands.models import Brand
from apps.brands.permissions import can_edit, can_publish
from apps.brands.registry import LANGUAGES, SITES
from apps.content.admin_ui.editorial_lists import live_note, page_state, with_editorial_revision
from apps.content.admin_ui.forms.demos import DemoForm
from apps.content.admin_ui.forms.media import UploadForm
from apps.content.admin_ui.forms.pages import CreatePageForm, PageEditorForm
from apps.content.admin_ui.forms.settings import MAX_MENU_LINKS, NAVIGATION_FIELDS, SEO_FIELDS
from apps.content.admin_ui.views.records import (
    LISTS,
    PAGE_LISTINGS,
    editor_url,
    editorial_context,
    label_locale,
    locale_branch,
    record_for,
    record_list_url,
    record_listing,
    website_pages_return_url,
)
from apps.content.admin_ui.website_pages import translation_create_url
from apps.content.media import create_asset
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings, PageKind
from apps.content.pages import canonical_path, create_page
from apps.content.publishing import history, publish, save_draft
from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from wagtail.admin import messages
from wagtail.models import Page
from workspace.settings_navigation import settings_header, settings_tabs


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
    return render(request, "workspace/editor/create.html", {
        **context, "form": form, "heading": heading, "active_brand": brand.pk, "brand": brand,
        "language": LANGUAGES[branch.page.locale.language_code] if branch else "", "upload": kind == "media",
        "list_label": LISTS[listing][0],
        "return_url": reverse("workspace_records", args=[listing], query={"brand": brand.pk}),
        "submit_label": submit_label, "creation_kind": kind, "workspace_nav_listing": listing,
    })


EDITOR_HISTORY_SIZE = 5


def ordered_history(obj):
    return history(obj).select_related("actor").order_by("-timestamp", "-pk")


@never_cache
@require_http_methods(["GET", "HEAD"])
def editorial_history(request, record_id, kind="page"):
    obj = record_for(kind, record_id)
    if not can_edit(request.user, obj.brand_id):
        raise PermissionDenied
    page = Paginator(ordered_history(obj), EDITOR_HISTORY_SIZE).get_page(request.GET.get("page"))
    section = request.GET.get("section") if kind == "locale" else None
    heading = str(obj) if kind in ("identity", "locale") else obj.get_latest_revision_as_object().title
    return render(request, "workspace/editor/history.html", {
        **editorial_context(request), "obj": obj, "kind": kind, "page_obj": page, "events": page,
        "heading": heading, "editor_back": editor_url(kind, obj, section=section), "settings_section": section,
        "active_brand": obj.brand_id, "workspace_nav_listing": record_listing(kind, obj),
    })


def settings_publication(record, draft):
    groups = (("Navigation", NAVIGATION_FIELDS), ("SEO defaults", SEO_FIELDS))
    if not record.live:
        return []
    return [label for label, fields in groups if any(
        getattr(record, field) != getattr(draft, field) for field in fields
    )]


def edit_record(request, kind, obj, form_type, heading, *, section=None):
    context = editorial_context(request)
    if not can_edit(request.user, obj.brand_id):
        raise PermissionDenied
    from_pages = kind == "page" and request.GET.get("source") == "pages"
    from_cases = kind == "page" and obj.kind == PageKind.CASE_STUDY and request.GET.get("source") == "cases"
    publishing = request.method == "POST" and request.POST.get("intent") == "publish"
    publisher = can_publish(request.user, obj.brand_id)
    if publishing and not publisher:
        raise PermissionDenied
    draft = obj.get_latest_revision_as_object() if obj.pk else obj
    form = form_type(request.POST if request.method == "POST" else None, record=obj, draft=draft,
                     **({"section": section} if section else {}))
    if request.method == "POST" and form.is_valid():
        asset_demos = {}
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
                    for slot, asset in form.library_placements():
                        if asset.pk not in asset_demos:
                            branch = locale_branch(obj.brand, obj.locale_code)
                            demo = Demo.objects.create(branch=branch, title=asset.title, live=False)
                            save_draft(demo, request.user, {"media_items": [{"assetId": asset.pk}]})
                            asset_demos[asset.pk] = demo
                        changes["media_slots"][slot] = [asset_demos[asset.pk].pk]
                revision = save_draft(saved, request.user, changes, expected_revision=form.cleaned_data["revision"])
                if publishing:
                    if asset_demos:
                        raise ValidationError("Save the page as a draft first, then publish the linked Work Demos.")
                    publish(saved, request.user, expected_revision=revision.pk)
        except ValidationError as error:
            form.add_error(None, forms.ValidationError(error.messages))
        else:
            if asset_demos:
                buttons = [messages.button(editor_url("demo", demo), f"Open Work Demo: {demo.title}")
                           for demo in asset_demos.values()]
                messages.success(request, "Page draft saved. Review and publish the linked Work Demos before publishing the page.",
                                 buttons=buttons)
            else:
                messages.success(request, "Published." if publishing else "Draft saved.")
            if from_pages or from_cases:
                return redirect(reverse("workspace_editor", args=[kind, saved.pk], query=request.GET))
            return redirect(editor_url(kind, saved, section=section))

    record_history = list(ordered_history(obj)[:EDITOR_HISTORY_SIZE + 1]) if obj.pk else []
    translations = []
    preview_pages = []
    rich_text_links = []
    listing = "pages" if from_pages else record_listing(kind, obj)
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
    return_url = record_list_url(obj, listing)
    if from_pages:
        return_url = website_pages_return_url(request.GET)
    elif from_cases:
        filters = request.GET.copy()
        filters.pop("source", None)
        return_url = reverse("workspace_records", args=["cases"], query=filters)
    status = page_state(obj)
    is_settings = kind in ("identity", "locale")
    locale = obj.branch.page.locale.language_code if kind == "locale" else None
    seo_preview = {}
    if "seo_title" in form.fields:
        name = BrandSettings.objects.filter(brand_id=obj.brand_id, live=True, live_revision__isnull=False).values_list(
            "site_name", flat=True,
        ).first()
        seo_preview = {"seo_site_name": name or SITES[obj.brand_id].name}
        if kind == "page":
            title = LocaleSettings.objects.filter(
                branch__brand_id=obj.brand_id, branch__page__locale_id=obj.locale_id,
                live=True, live_revision__isnull=False,
            ).values_list("seo_title", flat=True).first()
            seo_preview["seo_fallback"] = title or ""
    return render(request, "workspace/editor/edit.html", {
        **context, **seo_preview,
        **(settings_header(obj.brand_id, active=section or "site", locale=locale) if is_settings else {}),
        "form": form, "obj": obj, "kind": kind, "heading": heading, "active_brand": obj.brand_id,
        "website": SITES[obj.brand_id].hostname, "language": label_locale(obj), "events": record_history[:EDITOR_HISTORY_SIZE],
        "history_url": reverse(f"workspace_{kind}_history", args=[obj.pk], query={
            "page": 2, **({"section": section} if section else {}),
        }) if len(record_history) > EDITOR_HISTORY_SIZE else "",
        "status": status, "live_note": live_note(obj, status), "brand_name": SITES[obj.brand_id].name,
        "publisher": publisher, "translations": translations, "compact_actions": True,
        "publish_on_edit": status == "Published" and not form.is_bound,
        "show_action_menu": kind == "page" or (
            kind == "demo" and (context["is_owner"] or bool(preview_pages and obj.latest_revision_id))
        ) or (is_settings and bool(obj.latest_revision_id or (obj.pk and context["is_owner"]))),
        "preview_pages": preview_pages, "rich_text_links": rich_text_links, "capability_url": capability_url, "workspace_nav_listing": listing,
        "list_label": LISTS[listing][0] if listing else "Settings",
        "return_url": return_url,
        "settings_tabs": settings_tabs(obj.brand_id, can_edit=True, owner=context["is_owner"],
                                       active=section or "site", locale=locale) if is_settings else None,
        "settings_section": section, "menu_limit": MAX_MENU_LINKS,
        "settings_pending_sections": settings_publication(obj, draft) if kind == "locale" else [],
        "workspace_nav_route": "workspace_brand_details" if is_settings else None,
    })


@never_cache
@require_http_methods(["GET", "POST"])
def editor(request, kind, record_id):
    if kind not in {"page", "demo"}:
        raise PermissionDenied
    obj = record_for(kind, record_id)
    form_type = PageEditorForm if kind == "page" else DemoForm
    return edit_record(request, kind, obj, form_type, obj.draft_title if kind == "page" else obj.title)
