from collections import defaultdict
from datetime import UTC, timedelta

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, F
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek, TruncYear
from django.urls import reverse
from django.utils.timezone import now

from apps.brands.models import Brand
from apps.brands.registry import LANGUAGES, SITES
from apps.content.admin_ui.views.records import editor_url
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings, ReviewEvent
from apps.content.pages import live_pages
from apps.inquiries.models import Inquiry, NotificationJob

EDITORIAL_MODELS = {ContentPage: "page", Demo: "demo", BrandSettings: "identity", LocaleSettings: "locale"}
EDITORIAL_LABELS = {"page": "Page", "demo": "Work Demo", "identity": "Site settings", "locale": "Locale settings"}


INQUIRY_INTERVALS = {
    "day": ("Day", TruncDay, "Last 7 days", "Daily totals", "M j", "M j, Y"),
    "week": ("Week", TruncWeek, "Latest 4 weeks", "Weekly totals", "M j", "M j, Y"),
    "month": ("Month", TruncMonth, "Last 6 months", "Monthly totals", "M", "F Y"),
    "year": ("Year", TruncYear, "Last 5 years", "Yearly totals", "Y", "Y"),
}


def inquiry_metrics(brand, *, interval="week"):
    records = Inquiry.objects.filter(brand_id=brand)
    new = records.filter(status=Inquiry.Status.NEW)
    latest = records.order_by("-created_at", "pk")
    did_fail = {"notification__status": NotificationJob.Status.FAILED}
    failed = latest.filter(**did_fail)
    failed_count = failed.count()
    recent = list(latest.exclude(**did_fail).select_related("assignee")[:5])
    return {
        "new": new.count(),
        "unassigned": new.filter(assignee__isnull=True).count(),
        "failed_count": failed_count,
        "failed": failed[:4] if failed_count else (),
        "recent": recent,
        "show_recent": bool(recent) or not failed_count,
        "inbox_url": reverse("workspace_inbox", query={"brand": brand}),
        "trend": inquiry_trend(records, interval),
        "new_url": reverse("workspace_inbox", query={"brand": brand, "status": "new"}),
        "unassigned_url": reverse("workspace_inbox", query={"brand": brand, "status": "new", "unassigned": 1}),
        "failed_url": reverse("workspace_inbox", query={"brand": brand, "delivery": 1}),
    }


def trend_points(values, ceiling):
    return " ".join(
        f"{round(index * 300 / (len(values) - 1))},{100 - round(value * 100 / ceiling)}"
        for index, value in enumerate(values)
    )


def trend_period(label, dates, end, counts):
    totals = [counts.get(day, 0) for day in dates]
    return {
        "label": label,
        "total": sum(totals),
        "start": dates[0],
        "end": end - timedelta(days=1),
        "buckets": list(zip(dates, totals)),
    }


def trend_dates(today, interval):
    if interval == "week":
        monday = today - timedelta(days=today.weekday())
        return [monday - timedelta(weeks=week) for week in range(8, 0, -1)], monday
    if interval == "day":
        dates = [today - timedelta(days=day) for day in range(6, -1, -1)]
    elif interval == "month":
        dates = []
        offset = today.year * 12 + today.month - 1
        for month_index in range(offset - 5, offset + 1):
            year, month = divmod(month_index, 12)
            dates.append(today.replace(year=year, month=month + 1, day=1))
    else:
        dates = [today.replace(year=year, month=1, day=1) for year in range(today.year - 4, today.year + 1)]
    return dates, today + timedelta(days=1)


def inquiry_trend(records, interval="week"):
    interval = interval if interval in INQUIRY_INTERVALS else "week"
    _, group, current_label, totals_label, axis_format, bucket_format = INQUIRY_INTERVALS[interval]
    as_of = now().astimezone(UTC)
    today = as_of.replace(hour=0, minute=0, second=0, microsecond=0)
    dates, end = trend_dates(today, interval)
    counts = dict(
        records.filter(created_at__gte=dates[0], created_at__lt=end, created_at__lte=as_of)
        .annotate(bucket=group("created_at", tzinfo=UTC))
        .values("bucket").annotate(total=Count("pk")).values_list("bucket", "total")
    )

    current_dates = dates[4:] if interval == "week" else dates
    periods = [trend_period(current_label, current_dates, end, counts)]
    current = [count for _, count in periods[0]["buckets"]]
    previous = []
    if interval == "week":
        periods.append(trend_period("Previous 4 weeks", dates[:4], current_dates[0], counts))
        previous = [count for _, count in periods[-1]["buckets"]]

    tick = max(1, (max(current + previous) + 3) // 4)
    last_index = len(current_dates) - 1
    # Thin the axis labels on longer charts; the detail rows still list each bucket.
    indices = range(len(current_dates)) if interval == "week" else (0, last_index // 2, last_index)
    return {
        "interval": interval,
        "choices": [
            (code, option[0], reverse("workspace_home", query={"period": code}, fragment="dashboard-inquiry-chart"))
            for code, option in INQUIRY_INTERVALS.items()
        ],
        "periods": periods,
        "totals_label": totals_label,
        "bucket_format": bucket_format,
        "axis_format": axis_format,
        "axis_labels": [(current_dates[index], round(index * 100 / last_index)) for index in indices],
        "current_points": trend_points(current, tick * 4),
        "previous_points": trend_points(previous, tick * 4) if previous else "",
        "ticks": [(value * tick, 100 - value * 25) for value in range(4, -1, -1)],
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
