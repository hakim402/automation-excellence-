import json
from datetime import timedelta
from hashlib import sha256
from hmac import compare_digest
from math import ceil

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from api.v1.content import LiveContent
from apps.content.models import PageKind

from .models import Inquiry, InquiryReceipt, NotificationJob, QuoteRateWindow

RECEIPT_TTL = timedelta(hours=24)


def validate_live_selection(brand, payload, invalid):
    fields = dict(invalid)
    scope = LiveContent(brand, payload["locale"])
    path = payload["source_path"]
    if path and path not in scope.by_path:
        fields["sourcePath"] = "invalid_source"
    key = payload["service_key"]
    if key and "serviceKey" not in fields and not any(
        page.kind == PageKind.SERVICE and page.service_key == key for page in scope.pages
    ):
        fields["serviceKey"] = "invalid_selection"
    ref = payload["capability_ref"]
    capability = next((page for page in scope.pages if
        page.kind == PageKind.CAPABILITY and page.service_key == key and page.capability_ref == ref
    ), None) if ref and "capabilityRef" not in fields else None
    if ref and not capability:
        fields["capabilityRef"] = "invalid_selection"
    return fields, capability


@transaction.atomic
def receive_quote(brand, key, payload):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    digest = sha256(encoded).hexdigest()
    lock = sha256(f"quote-intake:{brand.pk}:{key}".encode()).digest()[:8]
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", (int.from_bytes(lock, "big", signed=True),))

    now = timezone.now()
    receipt = InquiryReceipt.objects.filter(brand=brand, submission_id=key).first()
    if receipt:
        if receipt.expires_at > now:
            return ("retry" if compare_digest(receipt.digest, digest) else "conflict"), None
        receipt.delete()

    errors, capability = validate_live_selection(brand, payload, {})
    if errors:
        return "invalid", errors

    minute = now.replace(second=0, microsecond=0)
    window, _ = QuoteRateWindow.objects.select_for_update().get_or_create(brand=brand, starts_at=minute)
    if window.accepted >= settings.QUOTE_LIMIT_PER_MINUTE:
        return "limited", max(1, ceil((minute + timedelta(minutes=1) - now).total_seconds()))
    window.accepted += 1
    window.save(update_fields=["accepted"])

    inquiry = Inquiry.objects.create(brand=brand, capability_title=capability.title if capability else "", **payload)
    NotificationJob.objects.create(inquiry=inquiry, due_at=now)
    InquiryReceipt.objects.create(
        brand=brand, submission_id=key, inquiry=inquiry, digest=digest, expires_at=now + RECEIPT_TTL,
    )
    return "created", None
