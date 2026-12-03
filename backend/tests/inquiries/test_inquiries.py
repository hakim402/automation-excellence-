import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, connection
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from apps.brands.models import Brand
from apps.content.catalog import ServiceKey
from apps.content.models import PageKind
from apps.content.pages import create_page
from apps.content.publishing import unpublish
from apps.inquiries.models import Inquiry, InquiryReceipt, NotificationJob, QuoteRateWindow

from tests.admin.test_brands import TOKENS
from tests.api.test_contract import FIXTURES
from tests.content.test_publishing import publish

SETTINGS = {
    "FRONTEND_TOKENS": TOKENS,
    "PASSWORD_HASHERS": ["django.contrib.auth.hashers.MD5PasswordHasher"],
}


def fixture_quote(name, **overrides):
    case = json.loads((FIXTURES / f"{name}.json").read_text())
    return {**case["request"]["body"], **overrides}


def post_quote(client, brand, body):
    return client.post("/api/v1/inquiries/", body, content_type="application/json",
                       HTTP_AUTHORIZATION=f"Bearer {TOKENS[brand]}")


def content_tree(owner, code, locale, *, service_catalog=False):
    brand = Brand.objects.get(pk=code)
    branch = brand.branches.get(page__locale__language_code=locale)
    home = create_page(actor=owner, parent=branch.page, kind=PageKind.HOME, title=brand.definition.name)
    publish(home, owner)
    contact = create_page(actor=owner, parent=home, kind=PageKind.CONTACT, title="Contact")
    publish(contact, owner)
    if not service_catalog:
        return None
    services = create_page(actor=owner, parent=home, kind=PageKind.SERVICES, title="Services")
    publish(services, owner)
    marketing = create_page(
        actor=owner, parent=services, kind=PageKind.SERVICE, title="Marketing",
        slug="digital-marketing", service_key=ServiceKey.DIGITAL_MARKETING,
    )
    publish(marketing, owner)
    web = create_page(
        actor=owner, parent=services, kind=PageKind.SERVICE, title="Web",
        slug="web", service_key=ServiceKey.WEB,
    )
    publish(web, owner)
    seo = create_page(
        actor=owner, parent=marketing, kind=PageKind.CAPABILITY, title="SEO",
        slug="seo", service_key=ServiceKey.DIGITAL_MARKETING,
    )
    publish(seo, owner)
    return seo


@override_settings(**SETTINGS)
class InquiryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("quote-owner", "", "owner-password")
        content_tree(cls.owner, "automex", "en")
        cls.seo = content_tree(cls.owner, "infinity", "ps", service_catalog=True)

    def payload(self):
        return fixture_quote("infinity-ps-inquiry", capabilityRef=self.seo.capability_ref)

    def test_quote_fixtures_save_origin_and_retry_after_unpublishing(self):
        auto = fixture_quote("automex-en-inquiry", sourcePath="/en/contact/", serviceKey=None, capabilityRef=None)
        pashto = self.payload()
        accepted_auto = post_quote(self.client, "automex", auto)
        accepted_ps = post_quote(self.client, "infinity", pashto)
        for accepted in (accepted_auto, accepted_ps):
            self.assertEqual(accepted.status_code, 201)
            self.assertEqual(accepted.json(), {"status": "received"})
        self.assertEqual(Inquiry.objects.get(brand_id="automex").location, {"countryCode": "GB"})
        inquiry = Inquiry.objects.get(brand_id="infinity")
        self.assertEqual(inquiry.locale, "ps")
        self.assertEqual(inquiry.location, {"province": None, "city": "کابل"})
        self.assertEqual(inquiry.source_path, "/ps/services/digital-marketing/seo/")
        self.assertEqual(inquiry.service_key, "digital-marketing")
        self.assertEqual(inquiry.capability_ref, self.seo.capability_ref)
        self.assertEqual(NotificationJob.objects.count(), 2)
        self.assertEqual(InquiryReceipt.objects.count(), 2)
        unpublish(self.seo, self.owner)
        self.assertEqual(post_quote(self.client, "infinity", pashto).status_code, 200)
        normalized_retry = {**pashto, "name": f" {pashto['name']} ", "email": pashto["email"].upper()}
        self.assertEqual(post_quote(self.client, "infinity", normalized_retry).status_code, 200)
        changed = post_quote(self.client, "infinity", {**pashto, "description": "Changed details"})
        self.assertEqual(changed.status_code, 409)
        self.assertEqual(changed.json(), {"code": "submission_conflict", "fields": {}})
        unavailable = post_quote(self.client, "infinity", {**pashto, "submissionId": str(uuid4())})
        self.assertEqual(unavailable.json()["fields"], {
            "sourcePath": "invalid_source", "capabilityRef": "invalid_selection",
        })
        self.assertEqual(Inquiry.objects.count(), 2)

    def test_location_selection_and_locale_errors_fit_the_contract(self):
        payload = self.payload()
        wrong_locale = post_quote(self.client, "automex", payload)
        self.assertEqual(wrong_locale.status_code, 403)
        self.assertEqual(wrong_locale.json(), {"code": "forbidden", "fields": {}})
        broken = post_quote(self.client, "infinity", {
            **payload, "location": {"province": None, "city": None}, "serviceKey": "web",
        })
        self.assertEqual(broken.status_code, 422)
        self.assertEqual(broken.json(), {"code": "validation_failed", "fields": {
            "location": "invalid_location", "capabilityRef": "invalid_selection",
        }})
        auto = fixture_quote("automex-en-inquiry", sourcePath="/en/contact/", serviceKey=None,
                             capabilityRef=None, location={"countryCode": "ZZ"})
        self.assertEqual(post_quote(self.client, "automex", auto).json()["fields"], {"location": "invalid_location"})
        self.assertEqual(Inquiry.objects.count(), 0)

    @override_settings(QUOTE_LIMIT_PER_MINUTE=1)
    def test_failed_transaction_and_rate_limit(self):
        payload = self.payload()
        with patch("apps.inquiries.intake.NotificationJob.objects.create", side_effect=IntegrityError("simulated")):
            failed = post_quote(self.client, "infinity", payload)
        self.assertEqual(failed.status_code, 503)
        self.assertFalse(Inquiry.objects.exists())
        self.assertFalse(InquiryReceipt.objects.exists())
        self.assertFalse(NotificationJob.objects.exists())
        self.assertFalse(QuoteRateWindow.objects.exists())
        with patch("apps.inquiries.intake.timezone.now", return_value=timezone.now()):
            self.assertEqual(post_quote(self.client, "infinity", payload).status_code, 201)
            self.assertEqual(post_quote(self.client, "infinity", payload).status_code, 200)
            throttled = post_quote(self.client, "infinity", {**payload, "submissionId": str(uuid4())})
        self.assertEqual(throttled.status_code, 429)
        self.assertTrue(1 <= int(throttled["Retry-After"]) <= 60)


@override_settings(**SETTINGS)
class ConcurrentInquiryTests(TransactionTestCase):
    def test_simultaneous_duplicates_save_one_inquiry_and_job(self):
        call_command("setup_brands", verbosity=0)
        owner = get_user_model().objects.create_superuser("parallel-owner", "", "owner-password")
        content_tree(owner, "automex", "en")
        body = fixture_quote("automex-en-inquiry", sourcePath="/en/contact/", serviceKey=None, capabilityRef=None)
        barrier = Barrier(4)

        def submit():
            try:
                barrier.wait(timeout=15)
                return post_quote(Client(), "automex", body).status_code
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = [future.result(timeout=30) for future in [pool.submit(submit) for _ in range(4)]]
        self.assertEqual(sorted(results), [200, 200, 200, 201])
        self.assertEqual(Inquiry.objects.count(), 1)
        self.assertEqual(NotificationJob.objects.count(), 1)
        self.assertEqual(InquiryReceipt.objects.count(), 1)
