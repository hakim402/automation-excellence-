import logging
from collections import defaultdict
from functools import partial

from bs4 import BeautifulSoup
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import connection, models, transaction
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Cast
from django.utils.crypto import constant_time_compare, salted_hmac
from wagtail.models import Revision

from apps.brands.permissions import is_owner

from .media import TYPED_MEDIA_SLOTS
from .models import BrandSettings, ContentPage, Demo, LocaleSettings, MediaAsset, PageKind, PathAlias, PendingMediaDeletion
from .publishing import Action, history, locked_for, record, unpublish
from .storage import MEDIA_BACKUP_LOCK, private_media_storage

logger = logging.getLogger(__name__)


def records_to_delete(obj):
    if not isinstance(obj, ContentPage):
        return [obj]
    tree = obj.get_descendants(inclusive=True)
    records = list(ContentPage.objects.filter(pk__in=tree.values("pk"), brand_id=obj.brand_id,
                                               locale_id=obj.locale_id).order_by("path"))
    if len(records) != tree.count():
        raise ValidationError("This page has children outside its website and language. Move them before deleting it.")
    return records


def confirmation_token(records):
    scope = [(obj._meta.label, obj.pk, getattr(obj, "latest_revision_id", None)) for obj in records]
    return salted_hmac("workspace-content-deletion", repr(scope), algorithm="sha256").hexdigest()


def update_references(records, fields, clean, *, revision_fields=None):
    for values in records.values("pk", *fields).iterator():
        if changes := clean(values["pk"], values):
            records.filter(pk=values["pk"]).update(**changes)

    revisions = Revision.objects.filter(
        content_type=ContentType.objects.get_for_model(records.model),
        object_id__in=records.order_by().annotate(record_key=Cast("pk", models.CharField())).values("record_key"),
    )
    for revision in revisions.iterator():
        if changes := clean(int(revision.object_id), revision.content):
            if revision_fields:
                changes = {revision_fields.get(name, name): value for name, value in changes.items()}
            revisions.filter(pk=revision.pk).update(content={**revision.content, **changes})


def remove_page_references(obj, records):
    removed = {page.pk for page in records}
    removed_services = {page.service_key for page in records if page.kind == PageKind.SERVICE}
    link_ids = {str(pk) for pk in removed}
    parent_id = obj.get_parent().pk
    order_fields = {PageKind.SERVICE: ("service_order", obj.service_key),
                    PageKind.CAPABILITY: ("capability_order", obj.capability_ref)}

    def clean_pages(record_id, values):
        changes = {}
        if record_id == parent_id and obj.kind in order_fields:
            field, key = order_fields[obj.kind]
            order = values.get(field, [])
            if key in order:
                changes[field] = [entry for entry in order if entry != key]
        related = values.get("related_service_keys", [])
        if removed_services.intersection(related):
            changes["related_service_keys"] = [key for key in related if key not in removed_services]
        sections = values.get("home_sections", {})
        for name, section in sections.items():
            if (section.get("action") or {}).get("pageId") in removed:
                changes.setdefault("home_sections", dict(sections))[name] = {**section, "action": None}
        body = values.get("body", "")
        if "linktype" in body:
            html = BeautifulSoup(body, "html.parser")
            links = html.find_all("a", linktype="page", id=link_ids)
            for link in links:
                link.unwrap()
            if links:
                changes["body"] = str(html)
        return changes

    def clean_navigation(_record_id, values):
        changes = {}
        for field in ("header_links", "footer_links"):
            links = values.get(field, [])
            kept = [link for link in links if link.get("pageId") not in removed]
            if kept != links:
                changes[field] = kept
        return changes

    pages = ContentPage.objects.filter(brand_id=obj.brand_id, locale_id=obj.locale_id).exclude(pk__in=removed)
    update_references(pages, ("body", "home_sections", "service_order", "capability_order", "related_service_keys"),
                      clean_pages)
    settings = LocaleSettings.objects.filter(branch__brand_id=obj.brand_id, branch__page__locale_id=obj.locale_id)
    update_references(settings, ("header_links", "footer_links"), clean_navigation)
    PathAlias.objects.filter(page_id__in=removed).delete()


def remove_demo_placements(brand_id, locale_id, unavailable):
    all_slots = unavailable.get(None, set())

    def clean_placements(_record_id, values):
        slots = values.get("media_slots", {})
        remaining = dict(slots)
        for slot, ids in slots.items():
            blocked = all_slots | unavailable.get(slot, set())
            if blocked.intersection(ids):
                remaining[slot] = [pk for pk in ids if pk not in blocked]
                if not remaining[slot]:
                    del remaining[slot]
        return {"media_slots": remaining} if remaining != slots else {}

    pages = ContentPage.objects.filter(brand_id=brand_id, locale_id=locale_id)
    update_references(pages, ("media_slots",), clean_placements)


def remove_asset_references(obj, actor):
    def clean_items(items):
        remaining = []
        for item in items:
            if item.get("assetId") == obj.pk:
                continue
            cleaned = dict(item)
            if cleaned.get("posterId") == obj.pk:
                cleaned.pop("posterId")
            tracks = item.get("tracks", [])
            if any(track.get("assetId") == obj.pk for track in tracks):
                cleaned["tracks"] = [track for track in tracks if track.get("assetId") != obj.pk]
                if item.get("speech") and not cleaned["tracks"]:
                    continue
            remaining.append(cleaned)
        return remaining

    def clean_demo(_record_id, values):
        items = values.get("media_items", [])
        remaining = clean_items(items)
        return {"media_items": remaining} if items != remaining else {}

    def clean_logo(_record_id, values):
        return {"logo_asset_id": None} if values.get("logo_asset_id", values.get("logo_asset")) == obj.pk else {}

    demos = Demo.objects.filter(branch__brand_id=obj.brand_id)
    affected = []
    for demo in demos.select_related("latest_revision", "branch__page").iterator():
        current = demo.media_items
        latest = demo.latest_revision.content.get("media_items", []) if demo.latest_revision else current
        before = current if demo.live else latest
        remaining = clean_items(before)
        if remaining != before:
            affected.append((demo, remaining))

    update_references(demos, ("media_items",), clean_demo)
    remaining_asset_ids = {item["assetId"] for _, items in affected for item in items}
    asset_kinds = dict(MediaAsset.objects.filter(brand_id=obj.brand_id, pk__in=remaining_asset_ids)
                       .values_list("pk", "kind"))
    unavailable = defaultdict(lambda: defaultdict(set))
    for demo, items in affected:
        by_slot = unavailable[demo.branch.page.locale_id]
        if not items:
            by_slot[None].add(demo.pk)
            if demo.live:
                unpublish(demo, actor)
        else:
            kinds = {asset_kinds.get(item["assetId"]) for item in items}
            for slot, kind in TYPED_MEDIA_SLOTS.items():
                if kind not in kinds:
                    by_slot[slot].add(demo.pk)
    for locale_id, by_slot in unavailable.items():
        if by_slot:
            remove_demo_placements(obj.brand_id, locale_id, by_slot)

    settings = BrandSettings.objects.filter(brand_id=obj.brand_id)
    update_references(settings, ("logo_asset_id",), clean_logo, revision_fields={"logo_asset_id": "logo_asset"})


@transaction.atomic
def purge_media_deletion(deletion_id):
    deletion = PendingMediaDeletion.objects.select_for_update().filter(pk=deletion_id).first()
    if not deletion:
        return True
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [MEDIA_BACKUP_LOCK])
        if not cursor.fetchone()[0]:
            return False
    storage = private_media_storage()
    try:
        for name in filter(None, (deletion.original, deletion.rendition)):
            storage.delete(name)
    except OSError:
        logger.warning("File cleanup pending for media deletion %s.", deletion_id)
        return False
    deletion.delete()
    return True


@transaction.atomic
def delete_record(obj, actor, confirmation):
    obj = locked_for(obj, actor, lambda user, _: is_owner(user))
    records = records_to_delete(obj)
    if not constant_time_compare(confirmation_token(records), confirmation):
        raise ValidationError("This record or its child pages changed. Review the list and confirm again.")

    pending = None
    if isinstance(obj, ContentPage):
        remove_page_references(obj, records)
    elif isinstance(obj, Demo):
        remove_demo_placements(obj.brand_id, obj.branch.page.locale_id, {None: {obj.pk}})
    elif isinstance(obj, MediaAsset):
        remove_asset_references(obj, actor)
        pending = PendingMediaDeletion.objects.create(original=obj.original.name, rendition=obj.rendition.name or "")

    for item in records:
        history(item).delete()
        record(item, actor, Action.DELETED)
    try:
        if isinstance(obj, ContentPage):
            obj.delete(user=actor)
        else:
            obj.delete()
    except ProtectedError as error:
        raise ValidationError("Another record still depends on this item. Remove the reference before deleting.") from error
    if pending:
        transaction.on_commit(partial(purge_media_deletion, pending.pk), robust=True)
    return pending
