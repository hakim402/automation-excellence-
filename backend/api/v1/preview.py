import json

from django.views.decorators.csrf import csrf_exempt

from apps.content.media import logo_media, page_media
from apps.content.models import BrandSettings, LocaleSettings
from apps.content.previews import demo_overrides, load_grant

from .content import LiveContent, public_json, published_settings, serialize_page, serialize_site
from .scope import api_error, frontend_scope, resolve_scope


def preview_media(grant, page, identity):
    slots, page_files = page_media(page, demo_overrides=demo_overrides(grant), namespace=grant.digest)
    logo, logo_files = logo_media(identity, page.locale_code, namespace=grant.digest)
    return slots, logo, page_files | logo_files


def preview_context(brand, locale, raw):
    grant = load_grant(brand, locale, raw)
    if not grant:
        return None
    page = grant.page_revision.as_object()
    target = grant.revision.as_object()
    scope = LiveContent(brand, locale)
    identity, localized = published_settings(scope)
    if isinstance(target, BrandSettings):
        identity = target
    elif isinstance(target, LocaleSettings):
        localized = target
    return grant, scope, page, identity, localized


@csrf_exempt
@frontend_scope
def get_preview(request):
    if request.method != "POST" or request.content_type != "application/json":
        return api_error("invalid_request", 400)
    try:
        body = request.read(4097)
        if len(body) > 4096:
            return api_error("invalid_request", 400)
        data = json.loads(body)
    except (ValueError, UnicodeError):
        return api_error("invalid_request", 400)
    if not isinstance(data, dict) or set(data) != {"locale", "grant"}:
        return api_error("invalid_request", 400)
    brand, error = resolve_scope(request, data["locale"])
    if error is not None:
        return error
    if not (context := preview_context(brand, data["locale"], data["grant"])):
        return api_error("forbidden", 403)

    grant, scope, page, identity, localized = context
    slots, logo, _ = preview_media(grant, page, identity)
    return public_json({
        "page": serialize_page(scope, page, slots=slots),
        "site": serialize_site(scope, identity, localized, logo=logo),
    })
