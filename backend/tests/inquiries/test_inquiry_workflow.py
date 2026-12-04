from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.brands.models import Brand, NotificationRecipient, Role
from apps.brands.staff import save_staff
from apps.inquiries.delivery import alert_one, deliver_one
from apps.inquiries.models import (
    Inquiry, InquiryDeletion, InquiryEvent, InquiryNote, InquiryReceipt,
    NotificationJob, OperationsAlert,
)
from apps.inquiries.workflow import add_note, sweep_retention, update_inquiry

NOW = datetime(2026, 11, 30, 12, tzinfo=UTC)


def saved_inquiry(brand, **changes):
    portal = {"automex": ("en", {"countryCode": "US"}), "infinity": ("ps", {"province": None, "city": "کابل"})}
    locale, location = portal[brand.pk]
    values = {
        "brand": brand, "locale": locale, "name": f"{brand} Visitor", "email": "visitor@example.test",
        "description": "Private quote message", "location": location, "source_path": f"/{locale}/contact/",
        "created_at": NOW - timedelta(days=2), "service_key": "digital-marketing",
    }
    inquiry = Inquiry.objects.create(**(values | changes))
    NotificationJob.objects.create(inquiry=inquiry, due_at=min(inquiry.created_at, NOW))
    return inquiry


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    OPS_ALERT_URL="https://ops.example.test/notify",
    OPS_ALERT_TOKEN="test-only-alert-token",
)
class InquiryWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("local-owner", "owner@example.test", "test-owner")
        cls.automex = Brand.objects.get(pk="automex")
        cls.infinity = Brand.objects.get(pk="infinity")
        for name, assignments in (
            ("manager", {("infinity", Role.INQUIRY_MANAGER)}),
            ("other", {("automex", Role.INQUIRY_MANAGER)}),
            ("editor", {("infinity", Role.EDITOR)}),
        ):
            setattr(cls, name, save_staff(actor=cls.owner, account=None, assignments=assignments, data={
                "email": f"{name}@example.test", "first_name": name.title(), "last_name": "",
                "is_active": True, "temporary_password": "long-test-password",
            }))

    def test_owner_reviews_failed_inquiries_and_keeps_inbox_filters(self):
        inquiry = saved_inquiry(self.infinity, phone="+93 700 123 456")
        other = saved_inquiry(self.automex)
        NotificationJob.objects.filter(inquiry=inquiry).update(status=NotificationJob.Status.FAILED)
        filters = {"brand": "all", "q": inquiry.email, "sort": "oldest", "delivery": "1", "page": "1"}
        inbox = reverse("workspace_inbox", query=filters)
        detail = reverse("workspace_inquiry_detail", args=[inquiry.pk], query=filters)
        self.client.force_login(self.owner)
        response = self.client.get(inbox)
        self.assertEqual([row["item"].pk for row in response.context["rows"]], [inquiry.pk])
        self.assertContains(response, detail.replace("&", "&amp;"))
        response = self.client.get(detail)
        self.assertEqual(response.context["return_url"], inbox)
        self.assertContains(response, 'href="mailto:visitor%40example.test"')
        self.assertContains(response, 'href="tel:+93700123456"')
        self.assertContains(response, "Retry staff notification")
        self.assertRedirects(self.client.post(detail, {"action": "note", "note": "Follow-up"}), detail)
        self.assertEqual(self.client.get(reverse("workspace_inquiry_detail", args=[other.pk])).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(detail).status_code, 403)

    @override_settings(INQUIRY_REPLY_ADDRESSES={
        "automex": ("automex@example.test", "automex-inbox@example.test"),
        "infinity": ("infinity@example.test", "infinity-inbox@example.test"),
    })
    def test_customer_reply_is_reviewed_scoped_and_recorded_only_once(self):
        infinity = saved_inquiry(self.infinity, status=Inquiry.Status.IN_PROGRESS)
        automex = saved_inquiry(self.automex)
        target = reverse("workspace_inquiry_reply", args=[infinity.pk])
        other_target = reverse("workspace_inquiry_reply", args=[automex.pk])
        detail = reverse("workspace_inquiry_detail", args=[infinity.pk])
        message = {"subject": "Your estimate", "body": "Thanks for contacting us."}

        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(other_target).status_code, 403)
        self.assertEqual(self.client.post(other_target, {"intent": "preview", **message}).status_code, 403)
        self.assertEqual(self.client.post(target, {"intent": "send", "token": "invalid"}).status_code, 200)
        reviewed = self.client.post(target, {"intent": "preview", **message})
        self.assertContains(reviewed, "Review reply")
        self.assertEqual(len(mail.outbox), 0)
        token = reviewed.context["token"]
        edit = self.client.post(target, {"intent": "edit", "token": token})
        self.assertEqual(edit.context["form"].initial["body"], message["body"])
        for _ in range(2):
            self.assertRedirects(self.client.post(target, {"intent": "send", "token": token,
                                                          "recipient": "ignored@example.test"}), detail)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [infinity.email])
        self.assertEqual(mail.outbox[0].from_email, "infinity@example.test")
        self.assertEqual(mail.outbox[0].reply_to, ["infinity-inbox@example.test"])
        event = infinity.events.get(action=InquiryEvent.Action.REPLIED)
        self.assertEqual(event.actor, self.manager)
        self.assertEqual(event.change["result"], "accepted")
        infinity.refresh_from_db()
        self.assertEqual(infinity.status, Inquiry.Status.IN_PROGRESS)
        self.assertContains(self.client.get(detail), "Accepted by mail server")

        self.client.force_login(self.owner)
        self.assertContains(self.client.get(other_target), "automex@example.test")
        reviewed = self.client.post(other_target, {"intent": "preview", **message})
        with patch("apps.inquiries.replies.EmailMessage.send", side_effect=OSError):
            self.assertEqual(self.client.post(other_target, {"intent": "send", "token": reviewed.context["token"]}).status_code, 302)
        self.assertEqual(automex.events.get(action=InquiryEvent.Action.REPLIED).change["result"], "unconfirmed")

    def test_manager_inbox_assignment_status_notes_and_audit(self):
        inquiry = saved_inquiry(self.infinity, name="مشتري", capability_ref="known-ref", capability_title="SEO")
        hidden = saved_inquiry(self.automex)
        self.client.force_login(self.manager)
        inbox = self.client.get(reverse("workspace_inbox"), {"service": "digital-marketing"})
        self.assertContains(inbox, "مشتري")
        self.assertNotContains(inbox, hidden.name)
        details = reverse("workspace_inquiry_detail", args=[inquiry.pk])
        self.assertContains(self.client.get(details), "SEO")
        self.assertEqual(self.client.get(reverse("workspace_inquiry_detail", args=[hidden.pk])).status_code, 403)
        denied = self.client.post(details, {"action": "update", "status": "closed", "assignee": self.other.pk})
        self.assertContains(denied, "Select a valid choice")
        self.assertEqual(self.client.post(details, {
            "action": "update", "status": "in_progress", "assignee": self.manager.pk,
        }).status_code, 302)
        self.assertEqual(self.client.post(details, {"action": "note", "note": "Internal follow-up"}).status_code, 302)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.assignee, self.manager)
        self.assertEqual(inquiry.status, Inquiry.Status.IN_PROGRESS)
        self.assertContains(self.client.get(details), "Assignment changed")
        self.assertContains(self.client.get(details), "Internal follow-up")
        self.assertEqual(set(inquiry.events.values_list("action", flat=True)), {"assigned", "status", "noted"})
        self.assertFalse(inquiry.events.exclude(actor=self.manager).exists())
        self.assertIsNotNone(inquiry.events.first().recorded_at)
        self.assertEqual(self.client.post(reverse("workspace_inquiry_delete", args=[inquiry.pk])).status_code, 403)
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(details).status_code, 403)
        self.assertEqual(self.client.get(reverse("workspace_inbox")).status_code, 403)

        NotificationRecipient.objects.create(brand=self.infinity, user=self.manager)
        save_staff(actor=self.owner, account=self.manager, assignments={("infinity", Role.EDITOR)}, data={
            "email": self.manager.email, "first_name": "Manager", "last_name": "",
            "is_active": True, "temporary_password": "",
        })
        inquiry.refresh_from_db()
        self.assertIsNone(inquiry.assignee)
        self.assertFalse(NotificationRecipient.objects.filter(brand=self.infinity, user=self.manager).exists())

    def test_retry_schedule_terminal_alert_and_manual_requeue(self):
        inquiry = saved_inquiry(self.infinity)
        NotificationRecipient.objects.create(brand=self.infinity, user=self.manager)
        job = inquiry.notification
        when = NOW
        with patch("apps.inquiries.delivery.send_inquiry_email", side_effect=OSError("synthetic outage")):
            for delay in (timedelta(minutes=5), timedelta(minutes=30), timedelta(hours=2)):
                self.assertTrue(deliver_one(now=when))
                job.refresh_from_db()
                self.assertEqual(job.due_at, when + delay)
                self.assertFalse(deliver_one(now=when + delay - timedelta(seconds=1)))
                when += delay
            with self.assertLogs("apps.inquiries.delivery", level="WARNING") as log:
                self.assertTrue(deliver_one(now=when))
        self.assertNotIn(inquiry.description, " ".join(log.output))
        self.assertNotIn(inquiry.email, " ".join(log.output))
        job.refresh_from_db()
        self.assertEqual(job.status, NotificationJob.Status.FAILED)
        self.assertEqual(job.attempts, 4)
        self.assertTrue(Inquiry.objects.filter(pk=inquiry.pk).exists())
        alert = OperationsAlert.objects.get(job=job)

        with patch("apps.inquiries.delivery.requests.post", return_value=Mock(status_code=204)) as sender:
            self.assertTrue(alert_one(now=when))
            alert_body = sender.call_args.kwargs["json"]
            self.assertEqual(alert_body, {
                "event": "inquiry_delivery_failed", "brand": "infinity", "reference": str(inquiry.pk),
                "reason": "smtp_unavailable",
            })
        alert.refresh_from_db()
        self.assertEqual(alert.delivered_at, when)
        self.client.force_login(self.manager)
        details = reverse("workspace_inquiry_detail", args=[inquiry.pk])
        self.assertContains(self.client.get(details), "Retry staff notification")
        self.assertEqual(self.client.post(details, {"action": "retry"}).status_code, 302)
        job.refresh_from_db()
        self.assertEqual(job.status, NotificationJob.Status.PENDING)
        self.assertEqual(job.attempts, 0)
        self.assertEqual(NotificationJob.objects.filter(inquiry=inquiry).count(), 1)
        self.assertTrue(deliver_one(now=job.due_at))
        job.refresh_from_db()
        self.assertEqual(job.status, NotificationJob.Status.SENT)
        outbound = mail.outbox[0]
        self.assertEqual(outbound.bcc, [self.manager.email])
        for private in (inquiry.name, inquiry.email, inquiry.description):
            self.assertNotIn(private, outbound.body + outbound.subject)
        self.assertIn(str(inquiry.pk), outbound.body)
        self.assertIn(str(inquiry.pk), outbound.extra_headers["Message-ID"])

    def test_notification_without_an_eligible_recipient_stays_visible(self):
        inquiry = saved_inquiry(self.automex)
        NotificationRecipient.objects.create(brand=self.automex, user=self.other)
        get_user_model().objects.filter(pk=self.other.pk).update(is_active=False)
        with self.assertLogs("apps.inquiries.delivery", level="WARNING"):
            self.assertTrue(deliver_one(now=NOW))
        job = NotificationJob.objects.get(inquiry=inquiry)
        self.assertEqual(job.failure, "no_recipients")
        self.assertEqual(job.status, NotificationJob.Status.FAILED)
        self.assertTrue(OperationsAlert.objects.filter(job=job, delivered_at__isnull=True).exists())
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse("workspace_inbox")), "Delivery failed")

    def test_sweep_uses_latest_closure_and_deletes_linked_data(self):
        expired = saved_inquiry(self.infinity, status=Inquiry.Status.CLOSED, closed_at=datetime(2025, 11, 29, tzinfo=UTC))
        retained = saved_inquiry(self.infinity, status=Inquiry.Status.CLOSED, closed_at=datetime(2025, 10, 30, tzinfo=UTC))
        stale = saved_inquiry(self.infinity, created_at=datetime(2025, 11, 1, tzinfo=UTC))
        add_note(self.manager, expired.pk, "Private internal note")
        old_receipt = InquiryReceipt.objects.create(
            inquiry=expired, brand=self.infinity, submission_id=uuid4(), digest="0" * 64,
            expires_at=NOW + timedelta(hours=1),
        )
        expired_receipt = InquiryReceipt.objects.create(
            inquiry=stale, brand=self.infinity, submission_id=uuid4(), digest="0" * 64, expires_at=NOW,
        )
        OperationsAlert.objects.create(job=expired.notification, reason="no_recipients")
        with patch("apps.inquiries.workflow.timezone.now", return_value=NOW - timedelta(days=1)):
            update_inquiry(self.manager, retained.pk, status=Inquiry.Status.IN_PROGRESS, assignee=None)
            update_inquiry(self.manager, retained.pk, status=Inquiry.Status.CLOSED, assignee=None)

        deleted, flagged = sweep_retention(now=NOW)
        self.assertEqual((deleted, flagged), (1, 1))
        self.assertFalse(Inquiry.objects.filter(pk=expired.pk).exists())
        self.assertFalse(InquiryNote.objects.filter(inquiry=expired).exists())
        self.assertFalse(InquiryEvent.objects.filter(inquiry=expired).exists())
        self.assertFalse(NotificationJob.objects.filter(inquiry=expired).exists())
        self.assertFalse(OperationsAlert.objects.filter(job__inquiry=expired).exists())
        self.assertFalse(InquiryReceipt.objects.filter(pk__in=[old_receipt.pk, expired_receipt.pk]).exists())
        retained.refresh_from_db()
        stale.refresh_from_db()
        self.assertEqual(retained.closed_at, NOW - timedelta(days=1))
        self.assertTrue(stale.retention_review)
        audit = InquiryDeletion.objects.get(inquiry_id=expired.pk)
        self.assertIsNone(audit.actor)
        self.assertEqual(audit.brand, self.infinity)

        self.client.force_login(self.owner)
        delete = reverse("workspace_inquiry_delete", args=[retained.pk])
        self.assertContains(self.client.get(delete), "Delete inquiry")
        self.assertEqual(self.client.post(delete).status_code, 302)
        owner_audit = InquiryDeletion.objects.get(inquiry_id=retained.pk)
        self.assertEqual(owner_audit.actor, self.owner)
        self.assertEqual(owner_audit.reason, InquiryDeletion.Reason.OWNER)
