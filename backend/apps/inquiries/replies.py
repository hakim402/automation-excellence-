from smtplib import SMTPAuthenticationError, SMTPDataError, SMTPException, SMTPRecipientsRefused, SMTPSenderRefused
from uuid import uuid4

from django.conf import settings
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from .models import InquiryEvent
from .workflow import locked_inquiry, touch

REPLY_SALT = "workspace-inquiry-reply"
REPLY_PREVIEW_MAX_AGE = 30 * 60


def reply_identity(brand_id):
    if settings.RECOVERY_MODE or settings.EMAIL_BACKEND in {
        "django.core.mail.backends.console.EmailBackend",
        "django.core.mail.backends.dummy.EmailBackend",
        "django.core.mail.backends.filebased.EmailBackend",
    }:
        return None
    addresses = settings.INQUIRY_REPLY_ADDRESSES.get(brand_id)
    if not addresses:
        return None
    try:
        for address in addresses:
            validate_email(address)
    except ValidationError:
        return None
    return addresses


def prepare_reply(inquiry, actor, identity, fields):
    return signing.dumps({
        **fields, "key": uuid4().hex, "inquiry": str(inquiry.pk), "actor": str(actor.pk),
        "sender": identity[0], "reply_to": identity[1], "recipient": inquiry.email,
    }, salt=REPLY_SALT, compress=True)


def read_reply(token, inquiry, actor, identity):
    try:
        reply = signing.loads(token, salt=REPLY_SALT, max_age=REPLY_PREVIEW_MAX_AGE)
    except signing.BadSignature as error:
        raise ValidationError("This preview expired or changed. Review the reply again before sending.") from error
    if (reply["inquiry"], reply["actor"]) != (str(inquiry.pk), str(actor.pk)):
        raise ValidationError("This preview belongs to another inquiry or staff account.")
    if (reply["sender"], reply["reply_to"], reply["recipient"]) != (*identity, inquiry.email):
        raise ValidationError("An email address changed. Review the reply again before sending.")
    return reply


def send_reply(actor, pk, reply):
    # Claim the confirmation before making the external call so a retry cannot send it twice.
    with transaction.atomic():
        inquiry = locked_inquiry(actor, pk)
        if reply["recipient"] != inquiry.email:
            raise ValidationError("The requester’s email changed. Review the reply again before sending.")
        if inquiry.events.filter(action=InquiryEvent.Action.REPLIED, change__key=reply["key"]).exists():
            return None
        details = {key: reply[key] for key in ("key", "subject", "body", "sender", "reply_to", "recipient")}
        details["result"] = "unconfirmed"
        event = inquiry.events.create(actor=actor, action=InquiryEvent.Action.REPLIED, change=details)
        touch(inquiry, timezone.now())
        inquiry.save(update_fields=["last_activity_at", "retention_review"])

    with transaction.atomic():
        inquiry = locked_inquiry(actor, pk)
        if inquiry.email != reply["recipient"]:
            details["result"] = "failed"
        else:
            try:
                sent = EmailMessage(
                    subject=reply["subject"], body=reply["body"], from_email=reply["sender"],
                    to=[reply["recipient"]], reply_to=[reply["reply_to"]],
                ).send(fail_silently=False)
            except (SMTPAuthenticationError, SMTPDataError, SMTPRecipientsRefused, SMTPSenderRefused, ValueError):
                sent = 0
            except (OSError, SMTPException):
                # A lost connection can leave the SMTP acceptance unknown.
                sent = None
            if sent is not None:
                details["result"] = "accepted" if sent == 1 else "failed"
        event.change = details
        event.save(update_fields=["change"])
    return details["result"]
