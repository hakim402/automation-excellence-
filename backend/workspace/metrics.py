from collections import defaultdict
from datetime import UTC, timedelta

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, F
from django.db.models.functions import TruncWeek
from django.urls import reverse
from django.utils import timezone

from apps.brands.models import Brand
from apps.brands.registry import LANGUAGES, SITES
from apps.content.admin_ui.views.records import editor_url
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings, ReviewEvent
from apps.content.pages import live_pages
from apps.inquiries.models import Inquiry, NotificationJob

EDITORIAL_MODELS = {ContentPage: "page", Demo: "demo", BrandSettings: "identity", LocaleSettings: "locale"}
EDITORIAL_LABELS = {"page": "Page", "demo": "Work Demo", "identity": "Site settings", "locale": "Locale settings"}


def inquiry_metrics(brand):
    records = Inquiry.objects.filter(brand_id=brand)
    new = records.filter(status=Inquiry.Status.NEW)
    latest = records.order_by("-created_at", "pk")
    did_fail = {"notification__status": NotificationJob.Status.FAILED}
    failed = latest.filter(**did_fail)
    failed_count = failed.count()
    recent = list(latest.exclude(**did_fail).select_related("assignee")[:4])
    return {
        "new": new.count(),
        "unassigned": new.filter(assignee__isnull=True).count(),
        "failed_count": failed_count,
        "failed": failed[:4] if failed_count else (),
        "recent": recent,
        "show_recent": bool(recent) or not failed_count,
        "inbox_url": reverse("workspace_inbox", query={"brand": brand}),
        "trend": inquiry_trend(records),
        "new_url": reverse("workspace_inbox", query={"brand": brand, "status": "new"}),
        "unassigned_url": reverse("workspace_inbox", query={"brand": brand, "status": "new", "unassigned": 1}),
        "failed_url": reverse("workspace_inbox", query={"brand": brand, "delivery": 1}),
    }


def trend_points(values, ceiling):
    return " ".join(
        f"{index * 100},{100 - round(value * 100 / ceiling)}"
        for index, value in enumerate(values)
    )


def trend_period(label, dates, totals):
    return {
        "label": label,
        "total": sum(totals),
        "start": dates[0],
        "end": dates[-1] + timedelta(days=6),
        "weeks": list(zip(dates, totals)),
    }


def inquiry_trend(records):
    now = timezone.now().astimezone(UTC)
    monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    dates = [monday - timedelta(weeks=week) for week in range(8, 0, -1)]
    counts = dict(
        records.filter(created_at__gte=dates[0], created_at__lt=monday)
        .annotate(week=TruncWeek("created_at", tzinfo=UTC))
        .values("week").annotate(total=Count("pk")).values_list("week", "total")
    )
    if not counts:
        return None

    current = [counts.get(day, 0) for day in dates[4:]]
    previous = [counts.get(day, 0) for day in dates[:4]]
    tick = max(1, (max(current + previous) + 3) // 4)
    return {
        "periods": [
            trend_period("Latest 4 weeks", dates[4:], current),
            trend_period("Previous 4 weeks", dates[:4], previous),
        ],
        "current_points": trend_points(current, tick * 4),
        "previous_points": trend_points(previous, tick * 4),
        "ticks": [(value * tick, 100 - value * 25) for value in range(4, -1, -1)],
        "week_starts": dates[4:],
    }


def content_metrics(brand_code):
    live, missing = [], []
    locale_totals = []
    for brand in Brand.objects.filter(pk=brand_code):
        definition = brand.definition
        by_locale = {code: live_pages(brand, code) for code in definition.locales}
        for code, pages in by_locale.items():
            locale_totals.append({"brand": definition.name, "locale": LANGUAGES[code], "total": len(pages)})
            live.extend(page_row(page, code) for page in pages)
            if code == definition.default_locale:
                continue
            translated = {page.translation_key for page in pages}
            missing.extend(page_row(page, code) for page in by_locale[definition.default_locale]
                           if page.translation_key not in translated)

    drafts = []
    for model in EDITORIAL_MODELS:
        query = scoped_editorial_records(model, brand_code).select_related("latest_revision")
        for record in query.filter(latest_revision__isnull=False).exclude(live=True, latest_revision_id=F("live_revision_id")):
            drafts.append(editorial_row(record, record.latest_revision.object_str, record.latest_revision.created_at))
    drafts.sort(key=lambda row: row["when"], reverse=True)
    return {"live": live, "missing": missing, "drafts": drafts, "locales": locale_totals}


def page_row(page, locale):
    return {"title": page.title, "brand": SITES[page.brand_id].name, "locale": LANGUAGES[locale],
            "url": reverse("workspace_editor", args=["page", page.pk])}


def scoped_editorial_records(model, brand_code):
    query = model.objects.all()
    if model in (Demo, LocaleSettings):
        return query.filter(branch__brand_id=brand_code).select_related("branch__page__locale")
    query = query.filter(brand_id=brand_code)
    return query.select_related("locale") if model is ContentPage else query


def editorial_row(record, title, when):
    kind = EDITORIAL_MODELS[type(record)]
    if kind == "identity":
        locale = "All languages"
    elif kind == "locale":
        locale = LANGUAGES[record.branch.page.locale.language_code]
    else:
        locale = LANGUAGES[record.locale_code]
    return {"title": title, "brand": SITES[record.brand_id].name, "kind": EDITORIAL_LABELS[kind],
            "locale": locale, "url": editor_url(kind, record), "when": when}


def publishing_activity(brand_code):
    events = list(ReviewEvent.objects.filter(
        brand_id=brand_code,
        action__in=(ReviewEvent.Action.PUBLISHED, ReviewEvent.Action.UNPUBLISHED),
    ).select_related("revision").order_by("-pk")[:18])
    if not events:
        return []

    ids = defaultdict(set)
    unique_events = []
    for event in events:
        record_ids = ids[event.record_type_id]
        if event.record_id not in record_ids:
            record_ids.add(event.record_id)
            unique_events.append(event)

    types = ContentType.objects.get_for_models(*EDITORIAL_MODELS)
    records = {
        content_type.pk: scoped_editorial_records(model, brand_code).in_bulk(ids[content_type.pk])
        for model, content_type in types.items()
        if content_type.pk in ids
    }
    rows = []
    for event in unique_events:
        record = records.get(event.record_type_id, {}).get(event.record_id)
        if record is None:
            continue
        title = event.revision.object_str if event.revision_id else str(record)
        rows.append({
            **editorial_row(record, title, event.timestamp),
            "action": event.get_action_display(),
        })
        if len(rows) == 4:
            break
    return rows
