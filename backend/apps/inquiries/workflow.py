from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import DateTimeField, Func
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.brands.permissions import can_manage_inquiries, eligible_inquiry_users, require_owner
from apps.brands.models import NotificationRecipient

from .models import Inquiry, InquiryDeletion, InquiryEvent, InquiryNote, InquiryReceipt, NotificationJob, QuoteRateWindow

Action = InquiryEvent.Action


def locked_inquiry(actor, pk):
    obj = Inquiry.objects.select_for_update().get(pk=pk)
    if not can_manage_inquiries(actor, obj.brand_id):
        raise PermissionDenied
    return obj


def audit(inquiry, actor, action, **change):
    InquiryEvent.objects.create(inquiry=inquiry, actor=actor, action=action, change=change)


def touch(inquiry, now):
    inquiry.last_activity_at = now
    inquiry.retention_review = False


@transaction.atomic
def update_inquiry(actor, pk, *, status, assignee):
    if assignee:
        get_user_model().objects.select_for_update().get(pk=assignee.pk)
    inquiry = locked_inquiry(actor, pk)
    if status not in Inquiry.Status.values:
        raise ValidationError("Choose an inquiry status.")
    if assignee and not eligible_inquiry_users(inquiry.brand_id).filter(pk=assignee.pk).exists():
        raise ValidationError("Choose an active staff member with inquiry access for this brand.")
    now = timezone.now()
    if inquiry.assignee_id != (assignee.pk if assignee else None):
        audit(inquiry, actor, Action.ASSIGNED, before=inquiry.assignee_id, after=assignee.pk if assignee else None)
        inquiry.assignee = assignee
    if status != inquiry.status:
        audit(inquiry, actor, Action.STATUS, before=inquiry.status, after=status)
        inquiry.status = status
        if status == Inquiry.Status.CLOSED:
            inquiry.closed_at = now
    elif status == Inquiry.Status.CLOSED and inquiry.closed_at is None:
        inquiry.closed_at = now
    touch(inquiry, now)
    inquiry.save(update_fields=["assignee", "status", "closed_at", "last_activity_at", "retention_review"])
    return inquiry


def revoke_inquiry_access(actor, account, brands):
    NotificationRecipient.objects.filter(brand_id__in=brands, user=account).delete()
    assigned = Inquiry.objects.select_for_update().filter(brand_id__in=brands, assignee=account)
    for inquiry in assigned:
        audit(inquiry, actor, Action.ASSIGNED, before=account.pk, after=None)
    assigned.update(assignee=None, last_activity_at=timezone.now(), retention_review=False)


@transaction.atomic
def add_note(actor, pk, text):
    inquiry = locked_inquiry(actor, pk)
    text = text.strip()
    if not text or len(text) > 2000 or "\x00" in text:
        raise ValidationError("Enter a note of up to 2,000 characters.")
    note = InquiryNote.objects.create(inquiry=inquiry, actor=actor, text=text)
    audit(inquiry, actor, Action.NOTED)
    touch(inquiry, note.created_at)
    inquiry.save(update_fields=["last_activity_at", "retention_review"])
    return note


@transaction.atomic
def requeue(actor, pk):
    inquiry = locked_inquiry(actor, pk)
    job = NotificationJob.objects.select_for_update().filter(inquiry=inquiry).first()
    if not job or job.status != NotificationJob.Status.FAILED:
        raise ValidationError("Only failed notifications can be retried.")
    now = timezone.now()
    job.status = NotificationJob.Status.PENDING
    job.attempts = 0
    job.due_at = now
    job.failure = ""
    job.save(update_fields=["status", "attempts", "due_at", "failure"])
    audit(inquiry, actor, Action.RETRIED)
    touch(inquiry, now)
    inquiry.save(update_fields=["last_activity_at", "retention_review"])
    return job


def remove_inquiry(inquiry, *, actor, reason, now):
    InquiryDeletion.objects.create(
        inquiry_id=inquiry.pk, brand_id=inquiry.brand_id, actor=actor,
        reason=reason, deleted_at=now,
    )
    inquiry.delete()


@transaction.atomic
def delete_inquiry(actor, pk):
    require_owner(actor)
    inquiry = Inquiry.objects.select_for_update().get(pk=pk)
    remove_inquiry(inquiry, actor=actor, reason=InquiryDeletion.Reason.OWNER, now=timezone.now())


class AfterRetentionPeriod(Func):
    template = "(%(expressions)s + interval '12 months')"
    output_field = DateTimeField()


def sweep_retention(*, now=None):
    now = now or timezone.now()
    flagged = Inquiry.objects.exclude(status=Inquiry.Status.CLOSED).alias(
        retention_due=AfterRetentionPeriod(Coalesce("last_activity_at", "created_at")),
    ).filter(retention_due__lte=now, retention_review=False).update(retention_review=True)
    deleted = 0
    while True:
        with transaction.atomic():
            candidates = list(Inquiry.objects.select_for_update(skip_locked=True).alias(
                retention_due=AfterRetentionPeriod("closed_at"),
            ).filter(
                status=Inquiry.Status.CLOSED, retention_due__lte=now,
            ).order_by("closed_at", "pk")[:100])
            if not candidates:
                break
            for inquiry in candidates:
                remove_inquiry(inquiry, actor=None, reason=InquiryDeletion.Reason.EXPIRED, now=now)
                deleted += 1
    InquiryReceipt.objects.filter(expires_at__lte=now).delete()
    QuoteRateWindow.objects.filter(starts_at__lt=now - timedelta(days=1)).delete()
    return deleted, flagged
