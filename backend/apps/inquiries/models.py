from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.brands.registry import LANGUAGES
from apps.content.catalog import ServiceKey


class Inquiry(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_PROGRESS = "in_progress", "In Progress"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    brand = models.ForeignKey("brands.Brand", on_delete=models.PROTECT)
    locale = models.CharField(max_length=3, choices=list(LANGUAGES.items()))
    name = models.CharField(max_length=120)
    email = models.EmailField(max_length=254)
    company = models.CharField(max_length=160, null=True)
    phone = models.CharField(max_length=60, null=True)
    description = models.TextField()
    location = models.JSONField()
    source_path = models.TextField()
    service_key = models.CharField(max_length=24, choices=ServiceKey.choices, null=True)
    capability_ref = models.CharField(max_length=80, null=True)
    capability_title = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_inquiries",
    )
    last_activity_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    retention_review = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=["brand", "status", "-created_at"], name="inquiry_brand_status_created")]


class InquiryReceipt(models.Model):
    brand = models.ForeignKey("brands.Brand", on_delete=models.CASCADE)
    submission_id = models.UUIDField()
    inquiry = models.OneToOneField(Inquiry, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField(db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["brand", "submission_id"], name="one_receipt_per_brand_submission")
        ]


class NotificationJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    inquiry = models.OneToOneField(Inquiry, on_delete=models.CASCADE, related_name="notification")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    attempts = models.PositiveSmallIntegerField(default=0)
    due_at = models.DateTimeField(default=timezone.now)
    failure = models.CharField(max_length=32, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["status", "due_at"], name="notification_status_due")]


class QuoteRateWindow(models.Model):
    brand = models.ForeignKey("brands.Brand", on_delete=models.CASCADE)
    starts_at = models.DateTimeField(db_index=True)
    accepted = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["brand", "starts_at"], name="one_quote_window_per_brand"),
        ]


class InquiryNote(models.Model):
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name="notes")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    text = models.TextField(max_length=2000)
    created_at = models.DateTimeField(default=timezone.now)


class InquiryEvent(models.Model):
    class Action(models.TextChoices):
        ASSIGNED = "assigned", "Assignment changed"
        STATUS = "status", "Status changed"
        NOTED = "noted", "Internal note added"
        RETRIED = "retried", "Notification requeued"
        REPLIED = "replied", "Customer email reply"

    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=12, choices=Action.choices)
    recorded_at = models.DateTimeField(default=timezone.now)
    change = models.JSONField(default=dict)


class OperationsAlert(models.Model):
    job = models.OneToOneField(NotificationJob, on_delete=models.CASCADE, related_name="ops_alert")
    reason = models.CharField(max_length=32)
    due_at = models.DateTimeField(default=timezone.now)
    delivered_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)

    class Meta:
        indexes = [models.Index(fields=["delivered_at", "due_at"], name="ops_alert_delivery_due")]


class InquiryDeletion(models.Model):
    class Reason(models.TextChoices):
        OWNER = "owner", "Owner deletion"
        EXPIRED = "expired", "Closed retention elapsed"

    inquiry_id = models.UUIDField(unique=True)
    brand = models.ForeignKey("brands.Brand", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    reason = models.CharField(max_length=12, choices=Reason.choices)
    deleted_at = models.DateTimeField(default=timezone.now, db_index=True)
