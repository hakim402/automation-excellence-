from collections import Counter, defaultdict
from datetime import UTC, timedelta

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count, OuterRef, Subquery
from django.db.models.functions import TruncWeek
from django.urls import reverse
from django.utils import timezone

from content.models import BrandSettings, ContentPage, Demo, LocaleSettings, ReviewEvent
from content.pages import live_pages
from inquiries.models import Inquiry, NotificationJob

from .models import Brand, Role
from .registry import LANGUAGES, SITES


def scoped_brands(context, roles):
    active = context["active_brand"]
    return [code for code, assignments in context["workspace_roles"].items()
            if (active == "all" or active == code) and roles.intersection(assignments)]


def trend_points(values, ceiling):
    return " ".join(f"{index * 100},{100 - round(value * 100 / ceiling)}"
                    for index, value in enumerate(values))


def inquiry_metrics(codes):
    inbox = reverse("workspace_inbox", query={"brand": codes[0] if len(codes) == 1 else "all"})
    records = Inquiry.objects.filter(brand_id__in=codes)
    new = records.filter(status=Inquiry.Status.NEW)
    unassigned = new.filter(assignee__isnull=True)
    latest = records.select_related("brand").order_by("-created_at", "pk")
    now = timezone.now().astimezone(UTC)
    monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    dates = [monday - timedelta(weeks=week) for week in range(8, 0, -1)]
    counts = Counter()
    brand_totals = Counter()
    period = records.filter(created_at__gte=dates[0], created_at__lt=monday)
    for item in period.annotate(week=TruncWeek("created_at", tzinfo=UTC)).values("brand_id", "week").annotate(total=Count("pk")):
        counts[item["week"]] += item["total"]
        if item["week"] >= dates[4]:
            brand_totals[item["brand_id"]] += item["total"]
    current_counts = [counts[day] for day in dates[4:]]
    previous_counts = [counts[day] for day in dates[:4]]
    tick_step = max(1, (max(current_counts + previous_counts) + 3) // 4)
    ceiling = tick_step * 4
    brand_scale = max(1, max(brand_totals.values(), default=0))
    return {
        "new": new.count(), "unassigned": unassigned.count(), "recent": latest[:6],
        "failed": latest.filter(notification__status=NotificationJob.Status.FAILED)[:4],
        "inbox": inbox, "new_url": f"{inbox}&status=new",
        "unassigned_url": f"{inbox}&status=new&unassigned=1",
        "current": sum(current_counts), "previous": sum(previous_counts),
        "weeks": [{"date": current, "compare_date": previous, "count": counts[current],
                   "compare_count": counts[previous]}
                  for previous, current in zip(dates[:4], dates[4:])],
        "trend": {"current": trend_points(current_counts, ceiling), "previous": trend_points(previous_counts, ceiling),
                  "ticks": [(value * tick_step, 100 - value * 25) for value in range(4, -1, -1)]},
        "brands": [{"code": code, "name": SITES[code].name, "count": brand_totals[code],
                    "bar": round(brand_totals[code] * 100 / brand_scale)} for code in codes],
    }


def content_metrics(codes):
    live, missing = [], []
    locale_totals = []
    for brand in Brand.objects.filter(pk__in=codes).order_by("pk"):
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

    events = ReviewEvent.objects.filter(brand_id__in=codes).select_related("revision")
    latest = ReviewEvent.objects.filter(record_type_id=OuterRef("record_type_id"), record_id=OuterRef("record_id"))
    pending = events.filter(pk=Subquery(latest.order_by("-pk").values("pk")[:1]),
                            action=ReviewEvent.Action.SUBMITTED)
    upcoming = event_rows(pending.order_by("-pk"), codes)
    recent = event_rows(events.order_by("-pk")[:18], codes)[:8]
    return {"live": live, "missing": missing, "pending": upcoming, "recent": recent, "locales": locale_totals}


def page_row(page, locale):
    return {"title": page.title, "brand": SITES[page.brand_id].name, "locale": LANGUAGES[locale],
            "url": reverse("workspace_editor", args=["page", page.pk])}


def event_rows(events, codes):
    models = {ContentPage: "page", Demo: "demo", BrandSettings: "identity", LocaleSettings: "locale"}
    types = ContentType.objects.get_for_models(*models)
    events = list(events)
    ids = defaultdict(list)
    for event in events:
        ids[event.record_type_id].append(event.record_id)
    records = {}
    for model, content_type in types.items():
        if content_type.pk not in ids:
            continue
        query = model.objects.all()
        if model in (Demo, LocaleSettings):
            query = query.filter(branch__brand_id__in=codes).select_related("branch__page__locale")
        else:
            query = query.filter(brand_id__in=codes)
            if model is ContentPage:
                query = query.select_related("locale")
        records[content_type.pk] = query.in_bulk(ids[content_type.pk])

    rows = []
    for event in events:
        record = records.get(event.record_type_id, {}).get(event.record_id)
        if record is None or record.brand_id != event.brand_id:
            continue
        kind = models[type(record)]
        if kind == "identity":
            url = reverse("workspace_public_settings", args=[record.brand_id])
            locale = "All languages"
        elif kind == "locale":
            code = record.branch.page.locale.language_code
            url = reverse("workspace_locale_settings", args=[record.brand_id, code])
            locale = LANGUAGES[code]
        else:
            url = reverse("workspace_editor", args=[kind, record.pk])
            locale = LANGUAGES[record.locale_code]
        rows.append({"title": event.revision.object_str if event.revision_id else str(record),
                     "brand": SITES[record.brand_id].name, "code": record.brand_id, "locale": locale, "url": url,
                     "action": event.get_action_display(), "when": event.timestamp,
                     "is_demo": kind == "demo"})
    return rows
