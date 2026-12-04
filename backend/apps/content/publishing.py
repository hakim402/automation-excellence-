from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from wagtail.actions.unpublish import UnpublishAction
from wagtail.actions.unpublish_page import UnpublishPageAction

from apps.brands.models import Brand
from apps.brands.permissions import can_edit, can_publish

from .models import ContentPage, ReviewEvent
from .routes import paths_in_scope, record_publication_paths, validate_route

Action = ReviewEvent.Action
_UNSPECIFIED = object()


def history(obj):
    return ReviewEvent.objects.filter(
        record_type=ContentType.objects.get_for_model(obj), record_id=obj.pk
    )


def record(obj, actor, action, revision=None):
    return ReviewEvent.objects.create(
        record_type=ContentType.objects.get_for_model(obj),
        record_id=obj.pk,
        brand_id=obj.brand_id,
        actor=actor,
        action=action,
        revision=revision,
    )


def locked_for(obj, actor, permission):
    if not permission(actor, obj.brand_id):
        raise PermissionDenied
    Brand.objects.select_for_update().get(pk=obj.brand_id)
    record = type(obj)._default_manager.select_for_update().filter(pk=obj.pk).first()
    if record is None:
        raise ValidationError("This record no longer exists.")
    return record


@transaction.atomic
def save_draft(obj, actor, changes, *, expected_revision=_UNSPECIFIED):
    obj = locked_for(obj, actor, can_edit)
    if expected_revision is not _UNSPECIFIED and obj.latest_revision_id != expected_revision:
        raise ValidationError("This draft has changed. Reload before saving.")
    if changes.keys() - obj.editable_fields:
        raise ValidationError("One or more fields cannot be edited.")
    draft = obj.get_latest_revision_as_object()
    for field, value in changes.items():
        setattr(draft, field, value)
    if isinstance(draft, ContentPage):
        validate_route(draft)
    revision = draft.save_revision(user=actor, log_action=True)
    record(obj, actor, Action.DRAFTED, revision)
    return revision


@transaction.atomic
def draft_from_live(obj, actor, *, expected_revision):
    obj = locked_for(obj, actor, can_edit)
    if not obj.live or obj.latest_revision_id != obj.live_revision_id:
        raise ValidationError("The page has changed. Reload before creating a draft.")
    return save_draft(obj, actor, {}, expected_revision=expected_revision)


@transaction.atomic
def publish(obj, actor, *, expected_revision):
    obj = locked_for(obj, actor, can_publish)
    revision = obj.latest_revision
    if revision is None or revision.pk != expected_revision:
        raise ValidationError("This draft has changed. Reload before publishing.")
    if obj.live and obj.live_revision_id == revision.pk:
        raise ValidationError("This revision is already published.")
    candidate = revision.as_object()
    candidate.full_clean()
    if validate := getattr(candidate, "validate_publication", None):
        validate()
    page = isinstance(candidate, ContentPage)
    if page:
        if obj.get_ancestors().filter(live=False).exists():
            raise ValidationError("Publish the parent before its child.")
        before = paths_in_scope(obj.brand, obj.locale_code)
    revision.publish(user=actor, skip_permission_checks=True)
    if page:
        record_publication_paths(obj, before)
    return record(obj, actor, Action.PUBLISHED, revision)


@transaction.atomic
def restore(obj, actor, revision_id):
    obj = locked_for(obj, actor, can_edit)
    original = obj.revisions.filter(pk=revision_id).first()
    if original is None:
        raise ValidationError("Choose a revision of this record.")
    revision = original.as_object().save_revision(user=actor, log_action=True, previous_revision=original)
    record(obj, actor, Action.RESTORED, revision)
    return revision


@transaction.atomic
def unpublish(obj, actor, *, expected_revision=_UNSPECIFIED):
    obj = locked_for(obj, actor, can_publish)
    if not obj.live:
        raise ValidationError("This record is already unpublished.")
    if expected_revision is not _UNSPECIFIED and obj.live_revision_id != expected_revision:
        raise ValidationError("The live version has changed. Reload before unpublishing.")
    revision = obj.live_revision
    action = UnpublishPageAction if isinstance(obj, ContentPage) else UnpublishAction
    action(obj, user=actor).execute(skip_permission_checks=True)
    return record(obj, actor, Action.UNPUBLISHED, revision)
