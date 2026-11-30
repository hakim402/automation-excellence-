import re
from urllib.parse import unquote

from django.core.exceptions import ValidationError

from .models import PathAlias
from .pages import canonical_path, live_pages

PAGE_PATH = re.compile(r"/(?:[\w-]+/)+\Z")
MAX_PATH_BYTES = 2000
ESCAPED_SEPARATOR = re.compile(r"%2f", re.IGNORECASE)


def valid_path(path, locale):
    return (
        isinstance(path, str)
        and len(path) <= MAX_PATH_BYTES
        and path.startswith(f"/{locale}/")
        and PAGE_PATH.fullmatch(path) is not None
        and len(path.encode("utf-8")) <= MAX_PATH_BYTES
    )


def normalize_public_path(path, locale):
    if not isinstance(path, str) or len(path) > MAX_PATH_BYTES * 3 or ESCAPED_SEPARATOR.search(path):
        return None
    try:
        path = unquote(path, errors="strict")
    except UnicodeDecodeError:
        return None
    return path if valid_path(path, locale) else None


def paths_in_scope(brand, locale):
    return {page.pk: canonical_path(page) for page in live_pages(brand, locale)}


def validate_route(page):
    path = canonical_path(page)
    if not valid_path(path, page.locale_code):
        raise ValidationError("The path exceeds the URL length limit.")
    if PathAlias.objects.filter(brand_id=page.brand_id, locale_id=page.locale_id, path=path).exclude(
        page_id=page.pk
    ).exists():
        raise ValidationError(f'The path "{path}" is reserved by another page.')


def record_publication_paths(page, before):
    after = paths_in_scope(page.brand, page.locale_code)
    reserved = dict(PathAlias.objects.filter(brand_id=page.brand_id, locale_id=page.locale_id).values_list("path", "page_id"))
    for owner_id, path in after.items():
        if not valid_path(path, page.locale_code):
            raise ValidationError("The published path exceeds the URL length limit.")
        if reserved.get(path, owner_id) != owner_id:
            raise ValidationError(f'The path "{path}" is reserved by another page.')
    owners_by_path = {path: owner_id for owner_id, path in after.items()}
    for owner_id, old_path in before.items():
        if owner_id not in after or after[owner_id] == old_path:
            continue
        if owners_by_path.get(old_path, owner_id) != owner_id:
            raise ValidationError(f'The former path "{old_path}" is reserved by its published page.')
        if old_path not in reserved:
            PathAlias.objects.create(
                brand_id=page.brand_id, locale_id=page.locale_id, page_id=owner_id, path=old_path,
            )
