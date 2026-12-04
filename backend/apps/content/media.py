from dataclasses import dataclass
from hmac import compare_digest
from io import BytesIO
import re

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils.crypto import salted_hmac
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.brands.permissions import can_edit
from apps.brands.registry import LANGUAGES

from .models import BrandSettings, Demo, MediaAsset, PageKind
from .pages import live_pages

MEDIA_SLOTS = {
    PageKind.HOME: ("hero", "services", "featuredWork", "contact"),
    PageKind.SERVICE: ("hero", "featuredVideo"),
    PageKind.CAPABILITY: ("hero", "servicePreview", "demos"),
    PageKind.CASE_STUDY: ("cover", "media"),
}
GALLERY_SLOTS = {"demos", "media"}
TYPED_MEDIA_SLOTS = {"featuredVideo": MediaAsset.Kind.VIDEO, "cover": MediaAsset.Kind.IMAGE}
SAMPLE_LABELS = {"en": "Demo", "prs": "نمونه", "ps": "بېلګه"}
IMAGE_FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}
RECORD_REF = re.compile(r"([pb])([1-9][0-9]{0,18})\.([a-f0-9]{48})\Z")


@dataclass(frozen=True)
class Delivery:
    file: object
    content_type: str
    width: int | None = None


def valid_id(value):
    return type(value) is int and 0 < value <= 2**63 - 1


def create_asset(actor, brand, title, upload, *, kinds=None):
    if not can_edit(actor, brand.pk):
        raise PermissionDenied
    if not title.strip() or len(title) > 180:
        raise ValidationError("Enter an asset title of up to 180 characters.")
    if not 0 < upload.size <= 100 * 1024 * 1024:
        raise ValidationError("Upload a file smaller than 100 MB.")

    head = upload.read(16)
    upload.seek(0)
    rendition_data = None
    asset = MediaAsset(brand=brand, title=title.strip())
    if head.startswith((b"WEBVTT", b"\xef\xbb\xbfWEBVTT")):
        if upload.size > 1024 * 1024:
            raise ValidationError("Caption tracks must be smaller than 1 MB.")
        try:
            upload.read().decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise ValidationError("Caption tracks must use UTF-8 WebVTT.") from error
        extension, asset.kind, asset.content_type = "vtt", MediaAsset.Kind.CAPTIONS, "text/vtt"
    elif head[4:8] == b"ftyp":
        extension, asset.kind, asset.content_type = "mp4", MediaAsset.Kind.VIDEO, "video/mp4"
    else:
        try:
            with Image.open(upload) as image:
                if image.format not in IMAGE_FORMATS or image.width * image.height > 24_000_000:
                    raise ValidationError("Use a JPEG, PNG, or WebP image up to 24 megapixels.")
                extension, asset.content_type = IMAGE_FORMATS[image.format]
                oriented = ImageOps.exif_transpose(image)
                asset.width, asset.height = oriented.size
                oriented.thumbnail((1280, 1280))
                asset.rendition_width, asset.rendition_height = oriented.size
                with BytesIO() as buffer:
                    oriented.save(buffer, format="WEBP", quality=85)
                    rendition_data = buffer.getvalue()
            asset.kind = MediaAsset.Kind.IMAGE
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as error:
            raise ValidationError("Upload a valid image, MP4 video, or WebVTT caption track.") from error

    if kinds is not None and asset.kind not in kinds:
        raise ValidationError("This media type is not allowed in this field.")
    upload.seek(0)
    try:
        with transaction.atomic():
            asset.original.save(f"original.{extension}", upload, save=False)
            if rendition_data is not None:
                asset.rendition.save("rendition.webp", ContentFile(rendition_data), save=False)
            asset.save()
    except Exception:
        for file in (asset.original, asset.rendition):
            if file and file._committed:
                file.storage.delete(file.name)
        raise
    return asset


def validate_demo_media(demo, *, publishing):
    if publishing and (not demo.caption.strip() or not demo.media_items):
        raise ValidationError("Published demos need a caption and an asset.")
    if publishing and demo.origin == Demo.Origin.CLIENT and not demo.approval_reference.strip():
        raise ValidationError("Record the client's publication permission.")

    items = demo.media_items
    if not isinstance(items, list) or len(items) > 16:
        raise ValidationError("Use up to 16 assets per demo.")
    related_ids = set()
    for item in items:
        if (
            not isinstance(item, dict)
            or set(item) - {"assetId", "alt", "decorative", "posterId", "speech", "tracks"}
            or not valid_id(item.get("assetId"))
            or not isinstance(item.get("alt", ""), str)
            or type(item.get("decorative", False)) is not bool
            or type(item.get("speech", False)) is not bool
            or not isinstance(item.get("tracks", []), list)
            or len(item.get("tracks", [])) > len(LANGUAGES)
        ):
            raise ValidationError("The demo contains an invalid media item.")
        related_ids.add(item["assetId"])
        if item.get("posterId") is not None:
            if not valid_id(item["posterId"]):
                raise ValidationError("Choose an image for the video poster.")
            related_ids.add(item["posterId"])
        for track in item.get("tracks", []):
            if (
                not isinstance(track, dict) or set(track) != {"assetId", "locale", "label"}
                or not valid_id(track["assetId"]) or not isinstance(track["locale"], str)
                or track["locale"] not in LANGUAGES or not isinstance(track["label"], str)
                or not track["label"].strip()
            ):
                raise ValidationError("Each track needs a caption asset, language, and label.")
            related_ids.add(track["assetId"])
    assets = MediaAsset.objects.filter(brand_id=demo.brand_id, pk__in=related_ids).in_bulk()
    if set(assets) != related_ids:
        raise ValidationError("Choose media from this brand's library.")
    for item in items:
        asset = assets[item["assetId"]]
        if asset.kind == MediaAsset.Kind.CAPTIONS:
            raise ValidationError("Choose an image or video as the main asset.")
        if asset.kind == MediaAsset.Kind.IMAGE:
            if item.get("posterId") or item.get("tracks") or item.get("speech"):
                raise ValidationError("Posters, caption tracks, and speech settings apply to videos.")
            if publishing and not item.get("decorative") and not item.get("alt", "").strip():
                raise ValidationError("Informative images need alternative text.")
        if item.get("posterId") and assets[item["posterId"]].kind != MediaAsset.Kind.IMAGE:
            raise ValidationError("Choose an image for the video poster.")
        tracks = item.get("tracks", [])
        if any(assets[track["assetId"]].kind != MediaAsset.Kind.CAPTIONS for track in tracks):
            raise ValidationError("Choose WebVTT files for the caption tracks.")
        if len({track["locale"] for track in tracks}) != len(tracks):
            raise ValidationError("Use one caption track per language.")
        if publishing and item.get("speech") and not tracks:
            raise ValidationError("Videos with speech need a caption track.")


def validate_placements(page, *, publishing):
    slots = page.media_slots
    if not isinstance(slots, dict) or set(slots).difference(MEDIA_SLOTS.get(page.kind, ())):
        raise ValidationError("Choose supported placements for this page type.")
    for slot, demo_ids in slots.items():
        limit = 16 if slot in GALLERY_SLOTS else 1
        if (
            not isinstance(demo_ids, list) or len(demo_ids) > limit
            or not all(valid_id(demo_id) for demo_id in demo_ids)
            or len(set(demo_ids)) != len(demo_ids)
        ):
            raise ValidationError("Choose the permitted number of distinct demos for each placement.")
        selected = Demo.objects.filter(
            pk__in=demo_ids, branch__brand_id=page.brand_id, branch__page__locale_id=page.locale_id,
        )
        if selected.count() != len(demo_ids):
            raise ValidationError("Choose demos in the same brand and locale.")
        if publishing:
            for demo in selected:
                if not demo.live or demo.live_revision_id is None:
                    raise ValidationError("Publish this demo before using it on a live page.")
                if slot == "featuredVideo" and not has_kind(demo, MediaAsset.Kind.VIDEO):
                    raise ValidationError("Choose a demo with a featured video.")
                if slot == "cover" and not has_kind(demo, MediaAsset.Kind.IMAGE):
                    raise ValidationError("Choose a demo with a cover image.")


def has_kind(demo, kind):
    return MediaAsset.objects.filter(
        brand_id=demo.brand_id, kind=kind, pk__in=[item["assetId"] for item in demo.media_items],
    ).exists()


def asset_url(origin, locale, inclusion, asset, role, asset_map):
    key = f"{origin}:{locale}:{inclusion}:{asset.pk}:{role}"
    signature = salted_hmac("scoped-media-v1", key, algorithm="sha256").hexdigest()[:48]
    reference = f"{origin}.{signature}"
    rendition = asset.rendition
    asset_map[reference] = Delivery(
        rendition or asset.original, "image/webp" if rendition else asset.content_type, asset.rendition_width or asset.width,
    )
    return f"/media/{reference}/"


def media_item(origin, locale, inclusion, item, assets, asset_map, caption):
    asset = assets[item["assetId"]]
    poster = assets.get(item.get("posterId"))
    return {
        "kind": asset.kind,
        "url": asset_url(origin, locale, inclusion, asset, "main", asset_map),
        "alt": item.get("alt") or None,
        "caption": caption,
        "width": asset.rendition_width or asset.width,
        "height": asset.rendition_height or asset.height,
        "posterUrl": asset_url(origin, locale, inclusion, poster, "poster", asset_map) if poster else None,
        "tracks": [{
            "url": asset_url(origin, locale, inclusion, assets[track["assetId"]], "track", asset_map),
            "locale": track["locale"],
            "label": track["label"],
        } for track in item.get("tracks", []) if track["assetId"] in assets],
    }


def live_media_demos(page, selected):
    return Demo.objects.filter(
        pk__in=selected, branch__brand_id=page.brand_id,
        branch__page__locale_id=page.locale_id, live=True, live_revision__isnull=False,
    ).in_bulk()


def demo_assets(brand_id, demos):
    ids = set()
    for demo in demos.values():
        for item in demo.media_items:
            ids.add(item["assetId"])
            if item.get("posterId"):
                ids.add(item["posterId"])
            ids.update(track["assetId"] for track in item.get("tracks", []))
    return MediaAsset.objects.filter(brand_id=brand_id, pk__in=ids).in_bulk()


def page_media(page, *, demo_overrides=None, excluded_slots=(), namespace=""):
    demo_overrides = demo_overrides or {}
    placements = {slot: ids for slot, ids in page.media_slots.items() if slot not in excluded_slots}
    selected = {demo_id for ids in placements.values() for demo_id in ids}
    demos = live_media_demos(page, selected)
    for pk, draft in demo_overrides.items():
        if pk in selected and draft.brand_id == page.brand_id and draft.locale_code == page.locale_code:
            demos[pk] = draft

    assets = demo_assets(page.brand_id, demos)
    return render_page_media(page, placements, demos, assets, namespace)


def published_media_by_page(pages):
    if not pages:
        return {}
    first = pages[0]
    if any(page.brand_id != first.brand_id or page.locale_id != first.locale_id for page in pages):
        raise ValueError("Batch media must share a brand and locale.")
    selected = {demo_id for page in pages for ids in page.media_slots.values() for demo_id in ids}
    demos = live_media_demos(first, selected)
    assets = demo_assets(first.brand_id, demos)
    return {page.pk: render_page_media(page, page.media_slots, demos, assets, "") for page in pages}


def render_page_media(page, placements, demos, assets, namespace):
    slots = {}
    delivery = {}
    for slot, demo_ids in placements.items():
        slots[slot] = []
        for demo_id in demo_ids:
            if demo_id not in demos:
                continue
            demo = demos[demo_id]
            if demo.origin == Demo.Origin.SAMPLE:
                label = SAMPLE_LABELS[page.locale_code]
                caption = f"{demo.caption} ({label})" if demo.caption else label
            else:
                caption = demo.caption
            selected_items = demo.media_items
            if page.kind in (PageKind.SERVICE, PageKind.CAPABILITY) and slot in ("hero", "servicePreview"):
                selected_items = selected_items[:1]
            items = [
                media_item(f"p{page.pk}", page.locale_code, f"{namespace}:{slot}:{demo.pk}:{index}" if namespace
                           else f"{slot}:{demo.pk}:{index}", item, assets, delivery, caption)
                for index, item in enumerate(selected_items)
                if item["assetId"] in assets and (
                    slot not in TYPED_MEDIA_SLOTS or assets[item["assetId"]].kind == TYPED_MEDIA_SLOTS[slot]
                )
            ]
            if items:
                slots[slot].append({"caption": caption, "description": demo.description or None, "media": items})
    return slots, delivery


def logo_media(profile, locale, *, namespace=""):
    delivery = {}
    if not profile or not profile.logo_asset_id:
        return None, delivery
    asset = profile.logo_asset
    if not asset or asset.brand_id != profile.brand_id or asset.kind != MediaAsset.Kind.IMAGE:
        return None, delivery
    item = {"assetId": asset.pk, "alt": profile.site_name}
    placement = f"{namespace}:logo" if namespace else "logo"
    return media_item(f"b{profile.pk}", locale, placement, item, {asset.pk: asset}, delivery, None), delivery


def resolve_public_media(brand, locale, reference):
    match = RECORD_REF.fullmatch(reference)
    if not match:
        return None
    kind, record_id, _ = match.groups()
    if not valid_id(int(record_id)):
        return None
    if kind == "p":
        pages = live_pages(brand, locale)
        page = next((page for page in pages if str(page.pk) == record_id), None)
        hidden = () if any(page.kind == PageKind.CASE_STUDY for page in pages) else ("featuredWork",)
        delivery = page_media(page, excluded_slots=hidden)[1] if page else {}
    else:
        profile = BrandSettings.objects.filter(
            pk=record_id, brand=brand, live=True, live_revision__isnull=False,
        ).select_related("logo_asset").first()
        delivery = logo_media(profile, locale)[1]
    return next((file for key, file in delivery.items() if compare_digest(key, reference)), None)
