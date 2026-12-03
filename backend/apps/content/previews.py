from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
from wagtail.models import Revision

from apps.brands.permissions import can_edit

from .models import BrandSettings, ContentPage, Demo, LocaleSettings, PageKind, PreviewGrant
from .pages import live_pages

GRANT_TTL = timedelta(minutes=5)


def issue_grant(actor, revision, *, locale=None, context_page=None):
    target = revision.as_object()
    if not isinstance(target, (ContentPage, Demo, BrandSettings, LocaleSettings)):
        raise ValidationError("Choose a page, demo, or public settings revision.")
    if not can_edit(actor, target.brand_id):
        raise PermissionDenied
    if isinstance(target, ContentPage):
        page = target
        page_revision = revision
    elif isinstance(target, Demo):
        if not context_page or context_page.brand_id != target.brand_id or context_page.locale_code != target.locale_code:
            raise ValidationError("Choose a page that uses this demo in its locale.")
        page = context_page.get_latest_revision_as_object()
        if not any(target.pk in ids for ids in page.media_slots.values()):
            raise ValidationError("This page does not use the requested demo.")
        page_revision = context_page.latest_revision
    else:
        if isinstance(target, LocaleSettings):
            locale = target.branch.page.locale.language_code
            brand = target.branch.brand
        else:
            brand = target.brand
            locale = locale or brand.definition.default_locale
        if locale not in brand.definition.locales:
            raise ValidationError("Choose an enabled preview locale.")
        page = next((page for page in live_pages(brand, locale) if page.kind == PageKind.HOME), None)
        page_revision = page.live_revision if page else None
    if not page or not page_revision or (locale and locale != page.locale_code):
        raise ValidationError("A page revision is required for this preview.")

    selected = {pk for ids in page.media_slots.values() for pk in ids}
    draft_demos = dict(Demo.objects.filter(
        pk__in=selected, branch__brand_id=page.brand_id, branch__page__locale_id=page.locale_id,
        latest_revision__isnull=False,
    ).values_list("pk", "latest_revision_id")) if isinstance(target, (ContentPage, Demo)) else {}
    if isinstance(target, Demo):
        draft_demos[target.pk] = revision.pk

    now = timezone.now()
    PreviewGrant.objects.filter(expires_at__lte=now).delete()
    raw = token_urlsafe(32)
    grant = PreviewGrant.objects.create(
        digest=sha256(raw.encode("ascii")).hexdigest(), issued_by=actor, page_id=page.pk,
        revision=revision, page_revision=page_revision,
        demo_revisions={str(pk): rev for pk, rev in draft_demos.items()}, expires_at=now + GRANT_TTL,
    )
    return raw, grant


def load_grant(brand, locale, raw):
    if not isinstance(raw, str) or not raw.isascii() or len(raw) != 43:
        return None
    digest = sha256(raw.encode("ascii")).hexdigest()
    grant = PreviewGrant.objects.select_related("issued_by", "revision", "page_revision").filter(
        pk=digest, expires_at__gt=timezone.now(), page__brand=brand, page__locale__language_code=locale,
    ).first()
    return grant if grant and can_edit(grant.issued_by, brand.pk) else None


def demo_overrides(grant):
    revisions = Revision.objects.in_bulk(grant.demo_revisions.values())
    return {
        int(demo_id): revisions[revision_id].as_object()
        for demo_id, revision_id in grant.demo_revisions.items() if revision_id in revisions
    }
