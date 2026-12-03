import json

from django.http import JsonResponse
from django.db import DatabaseError
from django.views.decorators.csrf import csrf_exempt

from apps.inquiries.validation import PROPERTIES, normalize_quote, submission_id
from apps.inquiries.intake import receive_quote, validate_live_selection

from .scope import api_error, frontend_scope, resolve_scope


@csrf_exempt
@frontend_scope
def receive(request):
    if request.method != "POST" or request.content_type != "application/json":
        return api_error("invalid_request", 400)
    try:
        body = request.read(16385)
        if len(body) > 16384:
            return api_error("invalid_request", 400)
        data = json.loads(body)
    except (ValueError, UnicodeError, RecursionError):
        return api_error("invalid_request", 400)
    if not isinstance(data, dict) or set(data) - PROPERTIES or not (key := submission_id(data)):
        return api_error("invalid_request", 400)
    locale = data.get("locale")
    brand, error = resolve_scope(request, locale)
    if error is not None:
        return error

    payload, fields = normalize_quote(data, brand.pk, locale)
    if fields:
        errors, _ = validate_live_selection(brand, payload, fields)
        return api_error("validation_failed", 422, errors)
    try:
        result, details = receive_quote(brand, key, payload)
    except DatabaseError:
        return api_error("unavailable", 503)
    if result == "invalid":
        return api_error("validation_failed", 422, details)
    if result == "conflict":
        return api_error("submission_conflict", 409)
    if result == "limited":
        response = api_error("rate_limited", 429)
        response["Retry-After"] = str(details)
        return response
    return JsonResponse(
        {"status": "received"}, status=201 if result == "created" else 200,
        headers={"Cache-Control": "no-store"},
    )
