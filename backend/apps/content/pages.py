from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from wagtail.models import Page

from apps.brands.models import Brand, LocaleBranch
from apps.brands.permissions import can_edit

from .models import ContentPage, PageKind, ReviewEvent


@transaction.atomic
def create_page(*, actor, parent, kind, title, slug=None, service_key="", translation=None):
    from .publishing import record
    from .routes import validate_route

    parent = parent.specific
    if isinstance(parent, ContentPage):
        brand = parent.brand
    else:
        branch = LocaleBranch.objects.select_related("brand").filter(page=parent).first()
        if not branch:
            raise ValidationError("Choose a brand's locale branch or a content page.")
        brand = branch.brand
    if not can_edit(actor, brand.code):
        raise PermissionDenied
    Brand.objects.select_for_update().get(pk=brand.pk)
    parent = Page.objects.select_for_update().get(pk=parent.pk).specific
    options = {}
    if translation:
        if (
            translation.brand_id != brand.code
            or translation.kind != kind
            or translation.service_key != service_key
            or translation.locale_id == parent.locale_id
        ):
            raise ValidationError("Choose a counterpart with the same type, brand, and service in another locale.")
        translation_parent = translation.get_parent().specific
        if translation_parent.translation_key != parent.translation_key:
            raise ValidationError("Choose a translation under the matching parent translation.")
        if ContentPage.objects.filter(brand=brand, locale_id=parent.locale_id,
                                      translation_key=translation.translation_key).exists():
            raise ValidationError("A translation already exists in this language. Open it from Website Pages.")
        options["translation_key"] = translation.translation_key

    draft = ContentPage(
        brand=brand,
        locale=parent.locale,
        kind=kind,
        title=title,
        slug=slug or kind,
        service_key=service_key,
        live=False,
        has_unpublished_changes=True,
        owner=actor,
        **options,
    )
    parent.add_child(instance=draft)
    validate_route(draft)
    revision = draft.save_revision(user=actor, log_action=True)
    record(draft, actor, ReviewEvent.Action.DRAFTED, revision)
    return draft


def canonical_path(page):
    if page.kind == PageKind.HOME:
        return f"/{page.locale_code}/"
    home_path = f"/{page.brand_id}/{page.locale_code}/home/"
    if page.url_path.startswith(home_path) and page.url_path.endswith(f"/{page.slug}/"):
        return f"/{page.locale_code}/{page.url_path[len(home_path):]}"
    parent_path = page.get_parent().url_path
    if not parent_path.startswith(home_path):
        raise ValidationError("Page is outside its configured locale tree.")
    return f"/{page.locale_code}/{parent_path[len(home_path):]}{page.slug}/"


def live_pages(brand, locale):
    branch = brand.branches.select_related("page").filter(page__locale__language_code=locale).first()
    if not branch or not branch.page.live:
        return []
    live_parents = {branch.page.path}
    results = []
    candidates = ContentPage.objects.descendant_of(branch.page).filter(
        brand=brand, locale=branch.page.locale_id, live=True, live_revision__isnull=False,
    ).select_related("locale").order_by("path")
    for page in candidates:
        if page.path[:-page.steplen] in live_parents:
            results.append(page)
            live_parents.add(page.path)
    return results


def public_pages(brand, locale):
    pages = live_pages(brand, locale)
    if not any(page.kind == PageKind.CASE_STUDY for page in pages):
        return [page for page in pages if page.kind != PageKind.WORK]
    return pages


def ordered_children(parent, pages, *, kind, order, key):
    candidates = {
        key(page): page for page in pages
        if page.kind == kind and page.path[:-page.steplen] == parent.path
    }
    ordered = [candidates.pop(reference) for reference in order if reference in candidates]
    return ordered + list(candidates.values())


def ordered_capabilities(service, pages):
    return ordered_children(service, pages, kind=PageKind.CAPABILITY,
                            order=service.capability_order, key=lambda page: page.capability_ref)


def ordered_services(directory, pages, *, order=None):
    return ordered_children(directory, pages, kind=PageKind.SERVICE,
                            order=directory.service_order if order is None else order, key=lambda page: page.service_key)
