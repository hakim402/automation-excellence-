from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings

from brands.models import Brand, Role
from brands.staff import save_staff
from content.catalog import ServiceKey
from content.models import BrandSettings, ContentPage, LocaleSettings, PageKind, ReviewEvent
from content.pages import canonical_path, create_page, live_pages, ordered_capabilities
from content.publishing import approve, history, pending_review, restore, save_draft, send_back, submit, unpublish


def publish(obj, actor, reviewer=None):
    event = submit(obj, actor)
    return approve(obj, reviewer or actor, event.revision_id)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ContentReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser(
            "content-owner", "content-owner@example.test", "test-owner-password",
        )
        cls.editor, cls.publisher = [
            save_staff(
                actor=cls.owner, account=None, assignments={("infinity", role)},
                data={"email": f"{role}@example.test", "first_name": "Test", "last_name": role,
                      "is_active": True, "temporary_password": "unique-test-password"},
            )
            for role in (Role.EDITOR, Role.PUBLISHER)
        ]
        cls.catalog = {}
        cls.homes = {}
        infinity_default_home = None
        infinity_default_directory = None
        for code, locale in (("automex", "en"), ("infinity", "prs"), ("infinity", "ps"), ("infinity", "en")):
            brand = Brand.objects.get(pk=code)
            branch = brand.branches.get(page__locale__language_code=locale)
            home = create_page(
                actor=cls.owner, parent=branch.page, kind=PageKind.HOME, title=brand.definition.name,
                translation=infinity_default_home if code == "infinity" else None,
            )
            publish(home, cls.owner)
            directory = create_page(
                actor=cls.owner, parent=home, kind=PageKind.SERVICES, title="Services",
                translation=infinity_default_directory if code == "infinity" else None,
            )
            publish(directory, cls.owner)
            if code == "infinity" and locale == "prs":
                infinity_default_home = home
                infinity_default_directory = directory
            cls.homes[(code, locale)] = home

            for key in (ServiceKey if locale == brand.definition.default_locale else [ServiceKey.DIGITAL_MARKETING]):
                counterpart = cls.catalog.get((code, brand.definition.default_locale, key))
                service = create_page(
                    actor=cls.owner, parent=directory, kind=PageKind.SERVICE, title=key.label, slug=key,
                    service_key=key, translation=counterpart,
                )
                save_draft(service, cls.owner, {"goal": "Example goal", "body": "<p>Demo content</p>"})
                publish(service, cls.owner)
                cls.catalog[(code, locale, key)] = service
        cls.marketing = cls.catalog["infinity", "prs", ServiceKey.DIGITAL_MARKETING]
        cls.seo = create_page(
            actor=cls.editor, parent=cls.marketing, kind=PageKind.CAPABILITY,
            title="SEO", slug="seo", service_key=ServiceKey.DIGITAL_MARKETING,
        )
        save_draft(cls.seo, cls.editor, {"summary": "Original summary"})
        publish(cls.seo, cls.editor, cls.publisher)
        cls.video = create_page(
            actor=cls.editor, parent=cls.marketing, kind=PageKind.CAPABILITY,
            title="Video Marketing", slug="video-marketing", service_key=ServiceKey.DIGITAL_MARKETING,
        )
        publish(cls.video, cls.editor, cls.publisher)
        cls.ps_seo = create_page(
            actor=cls.editor, parent=cls.catalog["infinity", "ps", ServiceKey.DIGITAL_MARKETING],
            kind=PageKind.CAPABILITY, title="SEO", slug="seo", service_key=ServiceKey.DIGITAL_MARKETING,
            translation=cls.seo,
        )
        publish(cls.ps_seo, cls.editor, cls.publisher)

    def test_catalog_translations_and_isolated_parent_visibility(self):
        self.assertEqual(ContentPage.objects.filter(brand_id="automex", kind=PageKind.SERVICE).count(), 6)
        self.assertEqual(ContentPage.objects.filter(
            brand_id="infinity", locale__language_code="prs", kind=PageKind.SERVICE,
        ).count(), 6)
        self.assertEqual(self.seo.capability_ref, self.ps_seo.capability_ref)
        self.assertEqual(canonical_path(self.ps_seo), "/ps/services/digital-marketing/seo/")

        with self.assertRaises(PermissionDenied):
            unpublish(self.catalog["automex", "en", ServiceKey.DIGITAL_MARKETING], self.publisher)
        unpublish(self.marketing, self.publisher)
        brand = self.marketing.brand
        self.assertNotIn(self.seo, live_pages(brand, "prs"))
        self.assertIn(self.ps_seo, live_pages(brand, "ps"))
        other = self.catalog["automex", "en", ServiceKey.DIGITAL_MARKETING]
        self.assertIn(other, live_pages(other.brand, "en"))

    def test_review_keeps_live_summary_and_capability_order(self):
        revision = save_draft(self.seo, self.editor, {"summary": "Updated summary"})
        submitted = submit(self.seo, self.editor)
        self.assertEqual(submitted.revision_id, revision.pk)
        save_draft(self.marketing, self.editor, {"capability_order": [self.video.capability_ref, self.seo.capability_ref]})
        service_review = submit(self.marketing, self.editor)
        current = ContentPage.objects.get(pk=self.marketing.pk)
        self.assertEqual([item.pk for item in ordered_capabilities(current, live_pages(current.brand, "prs"))],
                         [self.seo.pk, self.video.pk])
        self.assertEqual(ContentPage.objects.get(pk=self.seo.pk).summary, "Original summary")
        with self.assertRaises(PermissionDenied):
            approve(self.seo, self.editor, revision.pk)
        approved = approve(self.seo, self.publisher, revision.pk)
        self.assertEqual(approved.actor, self.publisher)
        self.assertTrue(approved.timestamp)
        approve(self.marketing, self.publisher, service_review.revision_id)
        current.refresh_from_db()
        self.assertEqual([item.pk for item in ordered_capabilities(current, live_pages(current.brand, "prs"))],
                         [self.video.pk, self.seo.pk])
        self.assertEqual(ContentPage.objects.get(pk=self.seo.pk).summary, "Updated summary")

    def test_return_resubmit_and_restore_previous_version(self):
        original = ContentPage.objects.get(pk=self.seo.pk).live_revision
        revision = save_draft(self.seo, self.editor, {"summary": "New draft"})
        submit(self.seo, self.editor)
        returned = send_back(self.seo, self.publisher, revision.pk, "Clarify who this covers.")
        self.assertEqual(returned.feedback, "Clarify who this covers.")
        self.assertIsNone(pending_review(self.seo))
        with self.assertRaises(ValidationError):
            approve(self.seo, self.publisher, revision.pk)
        submit(self.seo, self.editor)
        approve(self.seo, self.publisher, revision.pk)
        restored = restore(self.seo, self.editor, original.pk)
        self.assertNotEqual(restored.pk, original.pk)
        self.assertEqual(restored.as_object().summary, "Original summary")
        self.assertEqual(ContentPage.objects.get(pk=self.seo.pk).summary, "New draft")
        publish(self.seo, self.editor, self.publisher)
        self.assertEqual(ContentPage.objects.get(pk=self.seo.pk).summary, "Original summary")
        self.assertTrue(history(self.seo).filter(action=ReviewEvent.Action.RESTORED, actor=self.editor).exists())
        self.assertFalse(history(self.seo).filter(actor__isnull=True).exists())

    def test_settings_review_uses_same_roles_and_scopes_navigation(self):
        brand = self.marketing.brand
        profile = BrandSettings.objects.create(brand=brand, site_name="Infinity", live=False)
        branch = brand.branches.get(page__locale__language_code="prs")
        settings = LocaleSettings.objects.create(branch=branch, live=False)
        save_draft(profile, self.editor, {"public_email": "contact@example.test"})
        publish(profile, self.editor, self.publisher)
        profile.refresh_from_db()
        self.assertTrue(profile.live)
        self.assertEqual(profile.public_email, "contact@example.test")
        with self.assertRaises(ValidationError):
            save_draft(settings, self.editor, {"header_links": [{"label": "Wrong locale", "pageId": self.ps_seo.pk}]})
        save_draft(settings, self.editor, {"header_links": [{"label": "SEO", "pageId": self.seo.pk}]})
        publish(settings, self.editor, self.publisher)
        revision = save_draft(settings, self.editor, {"seo_title": "Replacement SEO title"})
        submit(settings, self.editor)
        settings.refresh_from_db()
        self.assertEqual(settings.seo_title, "")
        self.assertEqual(settings.header_links[0]["pageId"], self.seo.pk)
        self.assertEqual(pending_review(settings).revision_id, revision.pk)

    def test_superseded_review_and_unpublished_parent(self):
        draft = save_draft(self.seo, self.editor, {"summary": "First update"})
        submit(self.seo, self.editor)
        save_draft(self.seo, self.editor, {"summary": "Second update"}, expected_revision=draft.pk)
        with self.assertRaises(ValidationError):
            approve(self.seo, self.publisher, draft.pk)
        with self.assertRaises(ValidationError):
            save_draft(self.seo, self.editor, {"summary": "Stale tab"}, expected_revision=draft.pk)
        pending = submit(self.seo, self.editor)
        unpublish(self.marketing, self.publisher)
        with self.assertRaises(ValidationError):
            approve(self.seo, self.publisher, pending.revision_id)
