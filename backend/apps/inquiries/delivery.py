from datetime import timedelta
import logging
from smtplib import SMTPException

import requests
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.brands.permissions import eligible_inquiry_users

from .models import NotificationJob, OperationsAlert

logger = logging.getLogger(__name__)
RETRY_DELAYS = (timedelta(minutes=5), timedelta(minutes=30), timedelta(hours=2))


def email_recipients(inquiry):
    approved = inquiry.brand.notification_recipients.values_list("user_id", flat=True)
    return sorted({
        address for address in eligible_inquiry_users(inquiry.brand_id).filter(pk__in=approved).values_list("email", flat=True)
        if address
    })


def send_inquiry_email(inquiry, recipients):
    path = reverse("workspace_inquiry_detail", args=[inquiry.pk])
    admin_url = settings.WAGTAILADMIN_BASE_URL.rstrip("/")
    hostname = inquiry.brand.site.hostname
    return EmailMessage(
        subject=f"{inquiry.brand.definition.name} · New inquiry",
        body=f"A new inquiry is available in Website Admin.\n\n{admin_url}{path}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        bcc=recipients,
        headers={"Message-ID": f"<quote-{inquiry.pk}@{hostname}>"},
    ).send(fail_silently=False) == 1


def send_operations_alert(alert):
    inquiry = alert.job.inquiry
    headers = {"Authorization": f"Bearer {settings.OPS_ALERT_TOKEN}"} if settings.OPS_ALERT_TOKEN else {}
    response = requests.post(
        settings.OPS_ALERT_URL, headers=headers, timeout=10, allow_redirects=False,
        json={"event": "inquiry_delivery_failed", "brand": inquiry.brand_id,
              "reference": str(inquiry.pk), "reason": alert.reason},
    )
    return 200 <= response.status_code < 300


def terminal(job, reason, now):
    job.status = NotificationJob.Status.FAILED
    job.failure = reason
    OperationsAlert.objects.update_or_create(
        job=job, defaults={"reason": reason, "due_at": now, "delivered_at": None, "attempts": 0},
    )
    logger.warning("Inquiry notification terminal failure brand=%s reference=%s reason=%s",
                   job.inquiry.brand_id, job.inquiry_id, reason)


@transaction.atomic
def deliver_one(*, now=None):
    supplied_now = now
    now = now or timezone.now()
    job = NotificationJob.objects.select_for_update(skip_locked=True, of=("self",)).select_related(
        "inquiry__brand__site",
    ).filter(status=NotificationJob.Status.PENDING, due_at__lte=now).order_by("due_at", "pk").first()
    if not job:
        return False

    inquiry = job.inquiry
    addresses = email_recipients(inquiry)
    job.attempts += 1
    if not addresses:
        terminal(job, "no_recipients", now)
    else:
        try:
            delivered = send_inquiry_email(inquiry, addresses)
        except (OSError, SMTPException, ValueError):
            delivered = False
        now = supplied_now or timezone.now()
        if delivered:
            job.status = NotificationJob.Status.SENT
            job.sent_at = now
            job.failure = ""
        elif job.attempts > len(RETRY_DELAYS):
            terminal(job, "smtp_unavailable", now)
        else:
            job.due_at = now + RETRY_DELAYS[job.attempts - 1]
            job.failure = "smtp_unavailable"
    job.save(update_fields=["attempts", "status", "sent_at", "failure", "due_at"])
    return True


@transaction.atomic
def alert_one(*, now=None):
    if not settings.OPS_ALERT_URL:
        return False
    now = now or timezone.now()
    alert = OperationsAlert.objects.select_for_update(skip_locked=True, of=("self",)).select_related(
        "job__inquiry",
    ).filter(delivered_at__isnull=True, due_at__lte=now).order_by("due_at", "pk").first()
    if not alert:
        return False
    alert.attempts += 1
    try:
        delivered = send_operations_alert(alert)
    except requests.RequestException:
        delivered = False
    if delivered:
        alert.delivered_at = now
    else:
        alert.due_at = now + timedelta(minutes=15)
        logger.warning("Operations alert delivery deferred reference=%s", alert.job.inquiry_id)
    alert.save(update_fields=["attempts", "delivered_at", "due_at"])
    return True
