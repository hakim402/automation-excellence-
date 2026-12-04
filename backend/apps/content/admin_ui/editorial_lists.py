from collections import Counter

from django.contrib.contenttypes.models import ContentType
from django.db.models import OuterRef, Subquery
from django.urls import reverse

from apps.brands.registry import LANGUAGES, SITES

from apps.content.catalog import ServiceKey
from apps.content.models import ContentPage, Demo, MediaAsset, PageKind, ReviewEvent
from apps.content.pages import ordered_services


def with_editorial_revision(query):
    content_type = ContentType.objects.get_for_model(query.model)
    events = ReviewEvent.objects.filter(record_type=content_type, record_id=OuterRef("pk")).order_by("-pk")
    return query.select_related("latest_revision").annotate(
        review_updated=Subquery(events.values("timestamp")[:1]),
    )


def editorial_value(record, field):
    revision = record.latest_revision
    if revision and revision.pk != record.live_revision_id and field in revision.content:
        return revision.content[field]
    return getattr(record, field)


def page_state(record):
    if record.live and record.latest_revision_id in (None, record.live_revision_id):
        return "Published"
    return "Draft"


def live_note(record, state):
    return "Older version is live" if record.live and state != "Published" else ""


def table_row(record, kind, cells, note=""):
    return {"id": record.pk, "title": editorial_value(record, "title"), "code": record.brand_id,
            "brand": SITES[record.brand_id].name, "note": note, "cells": cells,
            "url": reverse("workspace_editor", args=[kind, record.pk])}


def service_rows(records, languages, locale, status, search):
    columns = [label for _, label in languages]
    capable = Counter(page.path[:-page.steplen] for page in records if page.kind == PageKind.CAPABILITY)
    services = {}
    directories = []
    ranks = {
        page.pk: rank
        for directory in records if directory.kind == PageKind.SERVICES
        for rank, page in enumerate(ordered_services(directory, records, order=editorial_value(directory, "service_order")))
    }
    for page in records:
        if page.kind == PageKind.SERVICE:
            services.setdefault((page.brand_id, page.service_key), {})[page.locale_code] = page
        elif (not locale or locale == page.locale_code) and (
            page.kind == PageKind.SERVICES or not search or search in editorial_value(page, "title").casefold()
        ):
            row = table_row(page, "page", [], f"{page.get_kind_display()} · {LANGUAGES[page.locale_code]}")
            if page.kind == PageKind.SERVICES:
                row["reorder"] = f'{row["url"]}#service-order'
                row["language"] = LANGUAGES[page.locale_code]
            directories.append(row)
    rows = []
    orders = Counter()
    ordered = []
    for (brand, _), versions in services.items():
        representative = versions.get(locale or SITES[brand].default_locale) or next(iter(versions.values()))
        if not locale or locale in versions:
            ordered.append((representative, versions))
    def sort_key(item):
        page = item[0]
        brand = page.brand_id
        return brand, page.locale_code != (locale or SITES[brand].default_locale), page.locale_code, ranks.get(page.pk, 0), page.path

    for representative, versions in sorted(ordered, key=sort_key):
        brand = representative.brand_id
        orders[brand] += 1
        states = {code: page_state(page) for code, page in versions.items()}
        if status and status not in ([states[locale]] if locale else states.values()):
            continue
        if search and not any(search in editorial_value(page, "title").casefold() or search in editorial_value(page, "slug").casefold() for page in versions.values()):
            continue
        cells = []
        for code, label in languages:
            version = versions.get(code)
            if code in SITES[brand].locales:
                cell = {"status": states[code], "note": live_note(version, states[code]),
                        "url": reverse("workspace_editor", args=["page", version.pk])} if version else {"status": "Missing"}
                cells.append({"language": label, **cell})
            else:
                cells.append({"language": label, "text": "—"})
        row = table_row(representative, "page", cells, editorial_value(representative, "slug"))
        state = states[representative.locale_code]
        row.update(
            order=orders[brand], capability_count=capable[representative.path],
            summary=editorial_value(representative, "summary"), language=LANGUAGES[representative.locale_code],
            multilingual=len(SITES[brand].locales) > 1, status=state, live=representative.live,
            revision=representative.latest_revision_id, live_revision=representative.live_revision_id,
        )
        rows.append(row)
    return columns, rows, directories


def case_rows(records, status, service, search):
    rows, work_pages = [], []
    service_names = dict(ServiceKey.choices)
    for page in sorted(records, key=lambda page: (editorial_value(page, "title").casefold(), page.pk)):
        if page.kind == PageKind.WORK:
            work_pages.append(table_row(page, "page", [], LANGUAGES[page.locale_code]))
            continue
        state = page_state(page)
        related_services = editorial_value(page, "related_service_keys")
        if (status and status != state) or (service and service not in related_services) or (search and search not in editorial_value(page, "title").casefold()):
            continue
        permission = "Recorded" if editorial_value(page, "case_permission") else "Awaiting permission"
        if editorial_value(page, "case_is_demo"):
            permission = "Sample demo"
        slots = editorial_value(page, "media_slots")
        row = table_row(page, "page", [])
        row.update(
            status=state, live_note=live_note(page, state), live=page.live,
            revision=page.latest_revision_id, live_revision=page.live_revision_id,
            language=LANGUAGES[page.locale_code], locale=page.locale_code, permission=permission,
            summary=editorial_value(page, "summary"),
            services=", ".join(service_names[key] for key in related_services if key in service_names),
            cover=next(iter(slots.get("cover", [])), None), gallery_count=len(slots.get("media", [])),
        )
        rows.append(row)
    return [], rows, work_pages


def add_case_thumbnails(rows):
    covers = with_editorial_revision(Demo.objects.select_related("branch__page__locale")).in_bulk(
        {row["cover"] for row in rows if row["cover"]}
    )
    items = {pk: editorial_value(demo, "media_items") for pk, demo in covers.items()}
    assets = MediaAsset.objects.filter(kind=MediaAsset.Kind.IMAGE).in_bulk(
        {item["assetId"] for media in items.values() for item in media}
    )
    for row in rows:
        demo = covers.get(row["cover"])
        if demo and demo.brand_id == row["code"] and demo.locale_code == row["locale"]:
            row["asset"] = next(
                (asset for item in items[demo.pk] if (asset := assets.get(item["assetId"]))
                 and asset.brand_id == demo.brand_id), None,
            )


def demo_rows(records, codes, status, media_kind, search):
    records = sorted(records, key=lambda demo: (editorial_value(demo, "title").casefold(), demo.pk))
    items = {demo.pk: editorial_value(demo, "media_items") for demo in records}
    asset_ids = {item["assetId"] for media in items.values() for item in media if item.get("assetId")}
    assets = MediaAsset.objects.filter(brand_id__in=codes).in_bulk(asset_ids)
    placements = {}
    for page in ContentPage.objects.filter(brand_id__in=codes).select_related("latest_revision").order_by("path"):
        for slot, identifiers in editorial_value(page, "media_slots").items():
            for pk in identifiers:
                placements.setdefault(pk, []).append((editorial_value(page, "title"), slot))
    columns = ["Type", "Language", "Related content", "Placement", "Status"]
    rows = []
    for demo in records:
        if search and search not in editorial_value(demo, "title").casefold():
            continue
        state = page_state(demo)
        linked_assets = [assets[item["assetId"]] for item in items[demo.pk]
                         if item.get("assetId") in assets and assets[item["assetId"]].brand_id == demo.brand_id]
        if (status and status != state) or (media_kind and not any(asset.kind == media_kind for asset in linked_assets)):
            continue
        content = placements.get(demo.pk, [])
        page, slot = content[0] if content else ("—", "")
        slot_text = {
            "featuredVideo": "Featured video", "servicePreview": "Media on the parent service",
            "demos": "Capability gallery", "cover": "Cover image", "media": "Gallery",
        }.get(slot, slot.title() if slot else "—")
        label = ", ".join(dict.fromkeys(asset.get_kind_display() for asset in linked_assets)) or "No media"
        cells = [{"text": val} for val in (label, LANGUAGES[demo.locale_code], page, slot_text)] + [{"status": state, "note": live_note(demo, state)}]
        row = table_row(demo, "demo", cells, dict(demo.Origin.choices)[editorial_value(demo, "origin")])
        row.update(live=demo.live, revision=demo.latest_revision_id, live_revision=demo.live_revision_id,
                   media_label=label, language=LANGUAGES[demo.locale_code], placement_count=len(content), caption=editorial_value(demo, "caption"), approval=editorial_value(demo, "approval_reference"),
                   status=state, live_note=live_note(demo, state), asset=linked_assets[0] if linked_assets else None,
                   placement=page, placement_label=slot_text)
        rows.append(row)
    return columns, rows, []
