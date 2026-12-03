from django.urls import reverse

from apps.brands.registry import LANGUAGES, SITES

from apps.content.admin_ui.editorial_lists import editorial_value, live_note, page_state, with_editorial_revision
from apps.content.models import VARIABLE_SLUGS, ContentPage, PageKind
from apps.content.pages import live_pages


def translation_create_url(page, locale):
    return reverse("workspace_add_translation", args=["page", page.brand_id, locale], query={"translation": page.pk})


def update_time(page):
    dates = (page.review_updated, page.latest_revision_created_at, page.last_published_at)
    return max((date for date in dates if date is not None), default=None)


def row_for(page, locale, status, can_create=False, occupied=None):
    if status == "Missing":
        if occupied:
            action = "Open unlinked page"
            url = reverse("workspace_editor", args=["page", occupied.pk])
        elif can_create:
            action = "Create translation"
            url = translation_create_url(page, locale)
        else:
            action, url = "Translate parent first", ""
    else:
        action = "Edit"
        url = reverse("workspace_editor", args=["page", page.pk])
    kind = page.get_kind_display()
    if page.kind == PageKind.HOME:
        kind = "Homepage"
    elif page.kind in {PageKind.ABOUT, PageKind.CONTACT, PageKind.PRIVACY}:
        kind = "Company page"
    return {"title": page.title if status == "Missing" else editorial_value(page, "title"), "brand": SITES[page.brand_id].name, "code": page.brand_id,
            "kind": kind, "locale": LANGUAGES[locale], "title_locale": page.locale_code, "updated": update_time(page),
            "status": status, "note": live_note(page, status) if status != "Missing" else "", "action": action, "url": url}


def website_page_rows(brands, locale, search, status, missing_only):
    query = ContentPage.objects.filter(brand__in=brands).select_related("locale")
    pages = list(with_editorial_revision(query).order_by("brand_id", "locale__language_code", "path"))
    by_id = {page.pk: page for page in pages}
    by_path = {page.path: page for page in pages}
    by_translation = {(page.brand_id, page.locale_code, page.translation_key): page for page in pages}
    home_by_locale = {(page.brand_id, page.locale_code): page for page in pages if page.kind == PageKind.HOME}
    fixed_children = {(page.path[:-page.steplen], page.kind): page for page in pages if page.kind not in VARIABLE_SLUGS}
    missing_existing = set()
    missing_new = []
    if missing_only or status in ("", "Missing"):
        for brand in brands:
            default_locale = brand.definition.default_locale
            targets = [code for code in brand.definition.locales[1:] if not locale or code == locale]
            sources = live_pages(brand, default_locale) if targets else []
            for target_locale in targets:
                target_live = {page.translation_key for page in live_pages(brand, target_locale)}
                for source in sources:
                    if source.translation_key in target_live or source.pk not in by_id:
                        continue
                    counterpart = by_translation.get((brand.pk, target_locale, source.translation_key))
                    if counterpart:
                        missing_existing.add(counterpart.pk)
                        continue
                    source = by_id[source.pk]
                    parent = by_path.get(source.path[:-source.steplen])
                    parent_translation = by_translation.get((brand.pk, target_locale, parent.translation_key)) if parent else None
                    if source.kind == PageKind.HOME:
                        occupied = home_by_locale.get((brand.pk, target_locale))
                    else:
                        occupied = fixed_children.get((parent_translation.path, source.kind)) if parent_translation else None
                    missing_new.append(row_for(source, target_locale, "Missing",
                                               source.kind == PageKind.HOME or parent_translation is not None, occupied))

    rows = []
    for page in pages:
        if (locale and page.locale_code != locale) or (missing_only and page.pk not in missing_existing):
            continue
        page_status = page_state(page)
        if not status or status == page_status:
            rows.append(row_for(page, page.locale_code, page_status))
    if status in ("", "Missing"):
        rows.extend(missing_new)
    if search:
        query = search.casefold()
        rows = [row for row in rows if query in row["title"].casefold()]
    return rows
