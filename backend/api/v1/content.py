from django.http import JsonResponse
from wagtail.whitelist import DEFAULT_ELEMENT_RULES, Whitelister, attribute_rule, check_url

from apps.content.media import SAMPLE_LABELS, logo_media, page_media, published_media_by_page
from apps.content.models import HOME_SECTIONS, BrandSettings, LocaleSettings, PageKind, PathAlias
from apps.content.pages import canonical_path, ordered_capabilities, ordered_services, public_pages
from apps.content.routes import normalize_public_path

from .scope import api_error, frontend_scope, resolve_scope


class LiveContent:
    def __init__(self, brand, locale):
        self.brand = brand
        self.locale = locale
        self.pages = self.pages_for_locale(locale)
        self.by_id = {page.pk: page for page in self.pages}
        self.by_path = {canonical_path(page): page for page in self.pages}
        self.translations = None

    def pages_for_locale(self, locale):
        return public_pages(self.brand, locale)

    def alternates(self, page):
        if self.translations is None:
            self.translations = {}
            for locale in self.brand.definition.locales:
                if locale != self.locale:
                    self.translations[locale] = {
                        candidate.translation_key: canonical_path(candidate)
                        for candidate in self.pages_for_locale(locale)
                    }
        return [
            {"locale": locale, "path": paths[page.translation_key]}
            for locale, paths in self.translations.items() if page.translation_key in paths
        ]

    def link(self, link):
        page = self.by_id.get(link["pageId"]) if link else None
        return {"label": link["label"], "path": canonical_path(page)} if page else None

    def html(self, data):
        return PublicHtml(self.by_id).clean(data)


class PublicHtml(Whitelister):
    def __init__(self, pages_by_id):
        self.pages_by_id = pages_by_id
        allowed = ["[document]", "p", "br", "h2", "h3", "b", "i", "strong", "em", "ol", "ul", "li"]
        self.element_rules = {tag: DEFAULT_ELEMENT_RULES[tag] for tag in allowed}
        self.element_rules["a"] = self.link

    def clean_tag_node(self, doc, tag):
        if tag.name in {"script", "style", "iframe", "svg", "object", "template"}:
            tag.decompose()
        else:
            super().clean_tag_node(doc, tag)

    def link(self, tag):
        if tag.attrs.get("linktype") == "page":
            key = tag.attrs.get("id", "")
            page = self.pages_by_id.get(int(key)) if key.isascii() and key.isdecimal() and len(key) <= 19 else None
            tag.attrs = {"href": canonical_path(page)} if page else {}
        else:
            attribute_rule({"href": check_url})(tag)


def nullable(value):
    return value or None


def public_json(body):
    return JsonResponse(body, headers={"Cache-Control": "no-store"})


def first_media(slots, slot):
    demos = slots.get(slot, [])
    return demos[0]["media"][0] if demos else None


def service_card(page):
    return {"serviceKey": page.service_key, "title": page.title, "path": canonical_path(page), "summary": page.summary}


def service_cards(pages, media):
    for page in pages:
        card = service_card(page)
        if media is not None:
            slots, _ = media[page.pk]
            featured = first_media(slots, "featuredVideo")
            card["cardMedia"] = {"heroMedia": first_media(slots, "hero") or featured, "featuredVideo": featured}
        yield card


def service_capability(scope, page, media):
    slots, _ = page_media(page) if media is None else media[page.pk]
    gallery_media = first_media(slots, "demos")
    placement = first_media(slots, "servicePreview") or gallery_media or first_media(slots, "hero")
    card = {
        "capabilityRef": page.capability_ref,
        "title": page.title,
        "path": canonical_path(page),
        "summary": page.summary,
        "hasDemo": gallery_media is not None,
        "bodyHtml": scope.html(page.body),
        "previewMedia": placement,
    }
    if media is not None:
        assets = [item for demo in slots.get("demos", []) for item in demo["media"]]
        hero = first_media(slots, "hero")
        if hero:
            assets.append(hero)
        if placement:
            assets.insert(0, placement)
        card["cardMedia"] = {kind: next((item for item in assets if item["kind"] == kind), None)
                             for kind in ("image", "video")}
    return card


def public_title(page):
    if page.kind == PageKind.CASE_STUDY and page.case_is_demo:
        return f"{page.title} · {SAMPLE_LABELS[page.locale_code]}"
    return page.title


def work_card(page, media):
    slots, delivery = media[page.pk]
    cover = first_media(slots, "cover")
    supporting_images = []
    if cover:
        # URLs identify placements. Compare the backing files to skip the same image in multiple slots.
        seen = {delivery[cover["url"].split("/")[2]].file.name}
        for item in (asset for demo in slots.get("media", []) for asset in demo["media"]):
            if item["kind"] != "image":
                continue
            name = delivery[item["url"].split("/")[2]].file.name
            if name in seen:
                continue
            seen.add(name)
            supporting_images.append(item)
            if len(supporting_images) == 2:
                break

    return {
        "title": public_title(page),
        "path": canonical_path(page),
        "summary": page.summary,
        "cover": cover,
        "supportingImages": supporting_images if len(supporting_images) == 2 else [],
    }


def page_content(scope, page, slots, *, published):
    if page.kind == PageKind.HOME:
        sections = {}
        directory = next((item for item in scope.pages if item.kind == PageKind.SERVICES
                          and item.path[:-item.steplen] == page.path), None)
        services = ordered_services(directory, scope.pages) if directory else []
        stories = [item for item in scope.pages if item.kind == PageKind.CASE_STUDY]
        media = published_media_by_page([*services, *stories] if published else stories)
        work = [work_card(item, media) for item in stories]
        for name in HOME_SECTIONS:
            original = page.home_sections.get(name, {})
            displayed = name != "featuredWork" or bool(work)
            sections[name] = {
                "heading": original.get("heading", ""),
                "summary": original.get("summary", ""),
                "action": scope.link(original.get("action")) if displayed else None,
                "media": first_media(slots, name) if displayed else None,
            }
        sections["services"]["items"] = list(service_cards(services, media if published else None))
        sections["featuredWork"]["items"] = work
        return sections

    payload = {"bodyHtml": scope.html(page.body)}
    if page.kind == PageKind.SERVICES:
        services = ordered_services(page, scope.pages)
        payload["items"] = list(service_cards(services, published_media_by_page(services) if published else None))
    elif page.kind == PageKind.SERVICE:
        featured_video = first_media(slots, "featuredVideo")
        capabilities = ordered_capabilities(page, scope.pages)
        media = published_media_by_page(capabilities) if published else None
        payload.update(
            serviceKey=page.service_key, goal=page.goal, featuredVideo=featured_video,
            heroMedia=first_media(slots, "hero") or featured_video,
            capabilities=[service_capability(scope, item, media) for item in capabilities],
        )
    elif page.kind == PageKind.CAPABILITY:
        payload.update(serviceKey=page.service_key, capabilityRef=page.capability_ref,
                       summary=page.summary, demos=slots.get("demos", []),
                       heroMedia=first_media(slots, "hero") or first_media(slots, "demos"))
    elif page.kind == PageKind.WORK:
        stories = [item for item in scope.pages if item.kind == PageKind.CASE_STUDY]
        media = published_media_by_page(stories)
        payload["items"] = [work_card(item, media) for item in stories]
    elif page.kind == PageKind.CASE_STUDY:
        cover = first_media(slots, "cover")
        gallery = [asset for demo in slots.get("media", []) for asset in demo["media"]]
        payload.update(
            summary=page.summary,
            relatedServices=[service_card(item) for item in scope.pages
                             if item.kind == PageKind.SERVICE and item.service_key in page.related_service_keys],
            media=[cover, *gallery] if cover else gallery,
        )
    return payload


def serialize_page(scope, page, *, slots=None, published=False):
    if slots is None:
        slots, _ = page_media(page)
    return {
        "type": page.kind, "locale": scope.locale, "path": canonical_path(page), "title": public_title(page),
        "seo": {"title": nullable(page.seo_title), "description": nullable(page.search_description)},
        "alternates": scope.alternates(page),
        "content": page_content(scope, page, slots, published=published),
    }


def published_settings(scope):
    identity = BrandSettings.objects.filter(brand=scope.brand, live=True, live_revision__isnull=False).select_related(
        "logo_asset"
    ).first()
    localized = LocaleSettings.objects.filter(
        branch__brand=scope.brand, branch__page__locale__language_code=scope.locale,
        live=True, live_revision__isnull=False,
    ).first()
    return identity, localized


def serialize_site(scope, identity, localized, *, logo=None):
    if logo is None:
        logo = logo_media(identity, scope.locale)[0]
    return {
        "locale": scope.locale,
        "direction": "ltr" if scope.locale == "en" else "rtl",
        "siteName": identity.site_name if identity else scope.brand.definition.name,
        "publicEmail": nullable(identity.public_email) if identity else None,
        "publicPhone": nullable(identity.public_phone) if identity else None,
        "logo": logo,
        "headerLinks": [link for value in localized.header_links if (link := scope.link(value))] if localized else [],
        "footerLinks": [link for value in localized.footer_links if (link := scope.link(value))] if localized else [],
        "seoDefaults": {
            "title": nullable(localized.seo_title) if localized else None,
            "description": nullable(localized.seo_description) if localized else None,
        },
    }


def live_content(view):
    @frontend_scope
    def wrapped(request):
        if request.method != "GET":
            return api_error("invalid_request", 400)
        locale = request.GET.get("locale")
        brand, error = resolve_scope(request, locale)
        if error is not None:
            return error
        return view(request, LiveContent(brand, locale))
    return wrapped


@live_content
def get_page(request, scope):
    path = normalize_public_path(request.GET.get("path"), scope.locale)
    if path is None:
        return api_error("invalid_request", 400)
    if page := scope.by_path.get(path):
        return public_json({"kind": "page", "page": serialize_page(scope, page, published=True)})
    alias = PathAlias.objects.filter(
        brand=scope.brand, locale__language_code=scope.locale, path=path,
    ).first()
    if alias and (page := scope.by_id.get(alias.page_id)):
        return public_json({"kind": "redirect", "to": canonical_path(page)})
    return api_error("not_found", 404)


@live_content
def get_site(request, scope):
    return public_json(serialize_site(scope, *published_settings(scope)))


@live_content
def get_sitemap(request, scope):
    return public_json({"entries": [
        {"path": path, "alternates": scope.alternates(page)} for path, page in scope.by_path.items()
    ]})
