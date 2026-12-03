import re
from urllib.parse import quote

from django.conf import settings
from django.http import HttpResponse, StreamingHttpResponse

from apps.content.media import resolve_public_media

from .preview import preview_context, preview_media
from .scope import api_error, frontend_scope, resolve_scope

BYTE_RANGE = re.compile(r"bytes=([0-9]{0,19})-([0-9]{0,19})\Z")


def byte_range(value, length):
    match = BYTE_RANGE.fullmatch(value)
    if not match or length <= 0:
        return None
    start, end = match.groups()
    if not start:
        if not end or int(end) == 0:
            return None
        return max(length - int(end), 0), length - 1
    first = int(start)
    last = min(int(end), length - 1) if end else length - 1
    return (first, last) if 0 <= first <= last else None


def stream_file(file, start, length):
    with file.open("rb") as handle:
        handle.seek(start)
        remaining = length
        while remaining:
            chunk = handle.read(min(65536, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def send_media(request, delivery):
    file = delivery.file
    headers = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    }
    if not file.storage.exists(file.name):
        return api_error("not_found", 404)
    accel_prefix = settings.PRIVATE_MEDIA_ACCEL_PREFIX
    if accel_prefix:
        try:
            headers["X-Accel-Redirect"] = accel_prefix + quote(file.name, safe="/")
        except UnicodeError:
            return api_error("not_found", 404)
        return HttpResponse(content_type=delivery.content_type, headers=headers)

    total = file.size
    status = 200
    start, end = 0, total - 1
    headers["Accept-Ranges"] = "bytes"
    if request.headers.get("Range"):
        requested_range = byte_range(request.headers["Range"], total)
        if requested_range is None:
            return HttpResponse(status=416, headers={**headers, "Content-Range": f"bytes */{total}"})
        status = 206
        start, end = requested_range
        headers["Content-Range"] = f"bytes {start}-{end}/{total}"

    length = end - start + 1
    headers["Content-Length"] = str(length)
    if request.method == "HEAD":
        return HttpResponse(status=status, content_type=delivery.content_type, headers=headers)
    return StreamingHttpResponse(
        stream_file(file, start, length), status=status, content_type=delivery.content_type, headers=headers,
    )


@frontend_scope
def get_media(request, reference):
    if request.method not in {"GET", "HEAD"}:
        return api_error("invalid_request", 400)
    locale = request.GET.get("locale")
    brand, error = resolve_scope(request, locale)
    if error is not None:
        return error
    if "X-Preview-Grant" in request.headers:
        context = preview_context(brand, locale, request.headers["X-Preview-Grant"])
        if not context:
            return api_error("forbidden", 403)
        grant, _, page, identity, _ = context
        delivery = preview_media(grant, page, identity)[2].get(reference)
    else:
        delivery = resolve_public_media(brand, locale, reference)
    if not delivery:
        return api_error("not_found", 404)
    return send_media(request, delivery)
