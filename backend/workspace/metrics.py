from django.db.models import F
from django.urls import reverse

from apps.brands.models import Brand
from apps.brands.registry import LANGUAGES, SITES
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings
from apps.content.pages import live_pages
from apps.inquiries.models import Inquiry, NotificationJob

EDITORIAL_MODELS = {ContentPage: "page", Demo: "demo", BrandSettings: "identity", LocaleSettings: "locale"}


def inquiry_metrics(brand):
    records = Inquiry.objects.filter(brand_id=brand)
    new = records.filter(status=Inquiry.Status.NEW)
    failed = records.filter(notification__status=NotificationJob.Status.FAILED).order_by("-created_at", "pk")
    return {
        "new": new.count(),
        "unassigned": new.filter(assignee__isnull=True).count(),
        "failed": failed[:4],
        "new_url": reverse("workspace_inbox", query={"brand": brand, "status": "new"}),
        "unassigned_url": reverse("workspace_inbox", query={"brand": brand, "status": "new", "unassigned": 1}),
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
        url = reverse("workspace_public_settings", args=[record.brand_id])
        locale = "All languages"
    elif kind == "locale":
        code = record.branch.page.locale.language_code
        url = reverse("workspace_locale_settings", args=[record.brand_id, code])
        locale = LANGUAGES[code]
    else:
        url = reverse("workspace_editor", args=[kind, record.pk])
        locale = LANGUAGES[record.locale_code]
    return {"title": title, "brand": SITES[record.brand_id].name,
            "locale": locale, "url": url, "when": when}
