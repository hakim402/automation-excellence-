from functools import lru_cache
from io import BytesIO
import re
from urllib.parse import quote

from django.conf import settings
from django.http import HttpResponse, StreamingHttpResponse
from PIL import Image, ImageOps

from apps.content.media import resolve_public_media

from .preview import preview_context, preview_media
from .scope import api_error, frontend_scope, resolve_scope

IMAGE_WIDTHS = {"480": 480, "800": 800}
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


@lru_cache(maxsize=48)
def image_variant(storage, name, width):
    with storage.open(name, "rb") as file, Image.open(file) as source, BytesIO() as result:
        image = ImageOps.exif_transpose(source)
        image.thumbnail((width, image.height))
        image.save(result, format="WEBP", quality=74)
        return result.getvalue()


def send_media(request, delivery, width=None):
    file = delivery.file
    headers = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    }
    if not file.storage.exists(file.name):
        return api_error("not_found", 404)
    if width and delivery.width and width < delivery.width and delivery.content_type.startswith("image/"):
        try:
            image = image_variant(file.storage, file.name, width)
        except (OSError, Image.DecompressionBombError):
            return api_error("not_found", 404)
        return send_rendition(request, image, headers)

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


def send_rendition(request, image, headers):
    total = len(image)
    status = 200
    headers["Accept-Ranges"] = "bytes"
    if value := request.headers.get("Range"):
        if (selected := byte_range(value, total)) is None:
            return HttpResponse(status=416, headers={**headers, "Content-Range": f"bytes */{total}"})
        start, end = selected
        image = image[start:end + 1]
        headers["Content-Range"] = f"bytes {start}-{end}/{total}"
        status = 206
    headers["Content-Length"] = str(len(image))
    return HttpResponse(image if request.method == "GET" else b"", status=status,
                        content_type="image/webp", headers=headers)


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
    width = IMAGE_WIDTHS.get(request.GET.get("width")) if "X-Preview-Grant" not in request.headers else None
    return send_media(request, delivery, width)
