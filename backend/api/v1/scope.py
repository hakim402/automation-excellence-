from functools import wraps
from hmac import compare_digest

from django.conf import settings
from django.db import OperationalError
from django.http import JsonResponse

from apps.brands.models import Brand
from apps.brands.registry import LANGUAGES, SITES


def api_error(code, status, fields=None):
    response = JsonResponse({"code": code, "fields": fields or {}}, status=status)
    response["Cache-Control"] = "no-store"
    return response


def frontend_scope(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        scheme, _, credential = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not credential.isascii() or not credential:
            return api_error("unauthorized", 401)

        code = None
        for brand_code, token in settings.FRONTEND_TOKENS.items():
            if token and compare_digest(credential, token):
                code = brand_code
        if code is None:
            return api_error("unauthorized", 401)

        request.frontend_brand_code = code
        try:
            return view(request, *args, **kwargs)
        except OperationalError:
            return api_error("unavailable", 503)

    return wrapped


def resolve_scope(request, locale):
    if not isinstance(locale, str) or locale not in LANGUAGES:
        return None, api_error("invalid_request", 400)
    code = request.frontend_brand_code
    if locale not in SITES[code].locales:
        return None, api_error("forbidden", 403)
    brand = Brand.objects.select_related("site").filter(code=code).first()
    if brand is None:
        return None, api_error("unavailable", 503)
    return brand, None
