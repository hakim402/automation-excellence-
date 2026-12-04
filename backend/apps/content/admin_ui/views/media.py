from api.v1.media import send_media
from apps.brands.models import Brand
from apps.brands.permissions import can_edit
from apps.content.admin_ui.forms.media import MediaTitleForm, UploadForm
from apps.content.admin_ui.editorial_lists import editorial_value
from apps.content.admin_ui.views.records import editor_url, label_locale, media_library_return_url
from apps.content.media import Delivery, create_asset
from apps.content.models import BrandSettings, Demo, MediaAsset
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods, require_safe
from wagtail.admin import messages
from workspace.context import workspace_context


CAPTION_PREVIEW_LENGTH = 12_000


def asset_delivery(asset):
    rendition = asset.rendition
    if rendition and rendition.storage.exists(rendition.name):
        return Delivery(rendition, "image/webp")
    original = asset.original
    if original and original.storage.exists(original.name):
        return Delivery(original, asset.content_type)
    return None


def media_usage(asset):
    match = Q()
    for item in ({"assetId": asset.pk}, {"posterId": asset.pk}, {"tracks": [{"assetId": asset.pk}]}):
        match |= Q(media_items__contains=[item]) | Q(latest_revision__content__media_items__contains=[item])
    demos = Demo.objects.filter(match, branch__brand_id=asset.brand_id).select_related(
        "branch__page__locale", "latest_revision",
    ).order_by("title", "pk")
    usage = [
        {"title": editorial_value(demo, "title"), "context": label_locale(demo), "url": editor_url("demo", demo)}
        for demo in demos
    ]
    settings = BrandSettings.objects.filter(
        Q(logo_asset_id=asset.pk) | Q(latest_revision__content__logo_asset=asset.pk), brand_id=asset.brand_id,
    ).first()
    if settings:
        usage.append({"title": "Brand logo", "context": "Settings", "url": editor_url("identity", settings)})
    return usage


def media_preview(asset):
    delivery = asset_delivery(asset)
    text = ""
    if delivery and asset.kind == MediaAsset.Kind.CAPTIONS:
        try:
            with delivery.file.open("rb") as source:
                text = source.read(1024 * 1024).decode("utf-8-sig")
        except (OSError, UnicodeError):
            delivery = None
    return {
        "asset": asset, "available": bool(delivery), "caption": text[:CAPTION_PREVIEW_LENGTH],
        "caption_truncated": len(text) > CAPTION_PREVIEW_LENGTH, "usage": media_usage(asset),
    }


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


def media_for_editor(actor, record_id):
    obj = get_object_or_404(MediaAsset.objects.select_related("brand"), pk=record_id)
    if not can_edit(actor, obj.brand_id):
        raise PermissionDenied
    return obj


@never_cache
@require_safe
def asset(request, record_id):
    obj = media_for_editor(request.user, record_id)
    if delivery := asset_delivery(obj):
        return send_media(request, delivery)
    raise Http404("Media file is unavailable.")


@never_cache
@require_http_methods(["GET", "POST"])
def edit_asset(request, record_id):
    obj = media_for_editor(request.user, record_id)
    destination = media_library_return_url(request.GET, obj.brand_id)
    form = MediaTitleForm(request.POST if request.method == "POST" else None,
                          initial={"title": obj.title}, label_suffix="")
    form.fields["title"].widget.attrs["autofocus"] = True
    if request.method == "POST" and form.is_valid():
        if not MediaAsset.objects.filter(pk=obj.pk, brand_id=obj.brand_id).update(title=form.cleaned_data["title"]):
            raise Http404
        messages.success(request, "Media title saved.")
        return redirect(destination)
    return render(request, "workspace/media/edit.html", {
        **workspace_context(request), "active_brand": obj.brand_id, "workspace_nav_listing": "media",
        "asset": obj, "form": form, "return_url": destination,
    })
