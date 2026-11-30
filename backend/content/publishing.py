from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from wagtail.actions.unpublish import UnpublishAction
from wagtail.actions.unpublish_page import UnpublishPageAction

from brands.models import Brand
from brands.permissions import can_edit, can_publish

from .models import ContentPage, ReviewEvent
from .routes import paths_in_scope, record_publication_paths, validate_route

Action = ReviewEvent.Action
_UNSPECIFIED = object()


def history(obj):
    return ReviewEvent.objects.filter(
        record_type=ContentType.objects.get_for_model(obj), record_id=obj.pk
    )


def record(obj, actor, action, revision=None, feedback=""):
    return ReviewEvent.objects.create(
        record_type=ContentType.objects.get_for_model(obj),
        record_id=obj.pk,
        brand_id=obj.brand_id,
        actor=actor,
        action=action,
        revision=revision,
        feedback=feedback,
    )


def pending_review(obj):
    event = history(obj).order_by("-pk").first()
    return event if event and event.action == Action.SUBMITTED else None


def locked_for(obj, actor, permission):
    Brand.objects.select_for_update().get(pk=obj.brand_id)
    obj = type(obj)._default_manager.select_for_update().get(pk=obj.pk)
    if not permission(actor, obj.brand_id):
        raise PermissionDenied
    return obj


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
    previous_pending = pending_review(obj)
    revision = draft.save_revision(user=actor, log_action=True)
    if previous_pending:
        record(obj, actor, Action.SUPERSEDED, previous_pending.revision)
    record(obj, actor, Action.DRAFTED, revision)
    return revision


@transaction.atomic
def submit(obj, actor, *, expected_revision=_UNSPECIFIED):
    obj = locked_for(obj, actor, can_edit)
    if expected_revision is not _UNSPECIFIED and obj.latest_revision_id != expected_revision:
        raise ValidationError("This draft has changed. Reload before submitting.")
    if not obj.latest_revision or obj.live_revision_id == obj.latest_revision_id or pending_review(obj):
        raise ValidationError("Save a draft before submitting it for review.")
    return record(obj, actor, Action.SUBMITTED, obj.latest_revision)


def reviewed_revision(obj, revision_id):
    pending = pending_review(obj)
    if not pending or pending.revision_id != revision_id or obj.latest_revision_id != revision_id:
        raise ValidationError("This revision is no longer awaiting review.")
    return pending.revision


@transaction.atomic
def approve(obj, actor, revision_id):
    obj = locked_for(obj, actor, can_publish)
    revision = reviewed_revision(obj, revision_id)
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
def send_back(obj, actor, revision_id, feedback):
    obj = locked_for(obj, actor, can_publish)
    revision = reviewed_revision(obj, revision_id)
    feedback = feedback.strip()
    if not feedback:
        raise ValidationError("Supply feedback before returning a draft.")
    return record(obj, actor, Action.RETURNED, revision, feedback)


@transaction.atomic
def restore(obj, actor, revision_id):
    obj = locked_for(obj, actor, can_edit)
    original = obj.revisions.filter(pk=revision_id).first()
    if original is None:
        raise ValidationError("Choose a revision of this record.")
    previous_pending = pending_review(obj)
    revision = original.as_object().save_revision(user=actor, log_action=True, previous_revision=original)
    if previous_pending:
        record(obj, actor, Action.SUPERSEDED, previous_pending.revision)
    record(obj, actor, Action.RESTORED, revision)
    return revision


@transaction.atomic
def unpublish(obj, actor):
    obj = locked_for(obj, actor, can_publish)
    if not obj.live:
        raise ValidationError("This record is already unpublished.")
    revision = obj.live_revision
    action = UnpublishPageAction if isinstance(obj, ContentPage) else UnpublishAction
    action(obj, user=actor).execute(skip_permission_checks=True)
    return record(obj, actor, Action.UNPUBLISHED, revision)
