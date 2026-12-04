from apps.brands.permissions import require_owner
from apps.brands.registry import SITES
from apps.content.admin_ui.views.records import editor_url, label_locale, record_for, record_list_url, record_listing, website_pages_return_url
from apps.content.deletion import confirmation_token, delete_record, records_to_delete
from apps.content.models import ContentPage, MediaAsset, PageKind, PendingMediaDeletion
from apps.content.publishing import draft_from_live, publish, restore, unpublish
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods
from wagtail.admin import messages
from workspace.context import workspace_context


@never_cache
@require_POST
def editorial_action(request, kind, record_id, action):
    obj = record_for(kind, record_id)
    raw_id = request.POST.get("revision", "")
    revision = int(raw_id) if raw_id.isascii() and raw_id.isdecimal() and len(raw_id) <= 19 else None
    from_list = kind == "page" and request.POST.get("source") == "pages"
    try:
        if action == "restore":
            restore(obj, request.user, revision)
        elif action == "unpublish":
            if "revision" in request.POST:
                unpublish(obj, request.user, expected_revision=revision)
            else:
                unpublish(obj, request.user)
        elif kind in ("page", "demo") and action == "publish":
            publish(obj, request.user, expected_revision=revision)
        elif kind in ("page", "demo") and action == "draft":
            draft_from_live(obj, request.user, expected_revision=revision)
        else:
            raise Http404
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Publication state updated.")
    if kind == "demo" and request.POST.get("source") == "demos":
        return redirect(reverse("workspace_records", args=["demos"], query=request.GET))
    if kind == "page" and obj.kind == PageKind.CASE_STUDY and request.POST.get("source") == "cases":
        filters = request.GET.copy()
        filters.pop("case", None)
        return redirect(reverse("workspace_records", args=["cases"], query=filters))
    if from_list:
        if action == "draft":
            filters = request.GET.copy()
            filters["source"] = "pages"
            return redirect(reverse("workspace_editor", args=[kind, obj.pk], query=filters))
        return redirect(website_pages_return_url(request.GET))
    return redirect(editor_url(kind, obj))


@never_cache
@require_http_methods(["GET", "POST"])
def editorial_delete(request, kind, record_id):
    require_owner(request.user)
    obj = get_object_or_404(MediaAsset, pk=record_id) if kind == "media" else record_for(kind, record_id)
    listing = record_listing(kind, obj)
    destination = record_list_url(obj, listing)
    from_pages = kind == "page" and request.GET.get("source") == "pages"
    from_cases = kind == "page" and obj.kind == PageKind.CASE_STUDY and request.GET.get("source") == "cases"
    if from_pages:
        destination = website_pages_return_url(request.GET)
    elif from_cases:
        filters = request.GET.copy()
        filters.pop("source", None)
        filters.pop("case", None)
        destination = reverse("workspace_records", args=["cases"], query=filters)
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
    return render(request, "workspace/editor/delete.html", {
        **workspace_context(request), "active_brand": obj.brand_id, "workspace_nav_listing": listing,
        "brand_name": SITES[obj.brand_id].name, "language": label_locale(obj), "kind": kind,
        "record_title": obj.draft_title if isinstance(obj, ContentPage) else str(obj),
        "children": records[1:], "confirmation": confirmation_token(records) if records else "",
        "back": destination if from_pages or from_cases or kind == "media" else editor_url(kind, obj), "error": error_message,
    }, status=409 if error_message else 200)
