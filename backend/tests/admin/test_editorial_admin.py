from json import dumps
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.brands.models import Brand, NotificationRecipient, Role
from apps.brands.staff import save_staff
from apps.content.catalog import ServiceKey
from apps.content.media import create_asset
from apps.content.models import ContentPage, Demo, LocaleSettings, PageKind
from apps.content.pages import create_page
from apps.content.publishing import save_draft

from tests.admin.test_brands import TOKENS
from tests.content.test_media import DEMO_VIDEO
from tests.content.test_publishing import publish


@override_settings(FRONTEND_TOKENS=TOKENS, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class EditorialAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("admin-owner", "owner@example.test", "test-owner")
        for name, code, role in [
            ("editor", "infinity", Role.EDITOR), ("publisher", "infinity", Role.PUBLISHER),
            ("manager", "infinity", Role.INQUIRY_MANAGER), ("other", "automex", Role.INQUIRY_MANAGER),
        ]:
            setattr(cls, name, save_staff(actor=cls.owner, account=None, assignments={(code, role)}, data={
                "email": f"admin-{name}@example.test", "first_name": name, "last_name": "",
                "is_active": True, "temporary_password": "shop-admin-password",
            }))
        cls.brand = Brand.objects.get(pk="infinity")
        cls.branch = cls.brand.branches.get(page__locale__language_code="ps")
        cls.home = create_page(actor=cls.owner, parent=cls.branch.page, kind=PageKind.HOME, title="Infinity")
        publish(cls.home, cls.owner)
        services = create_page(actor=cls.owner, parent=cls.home, kind=PageKind.SERVICES, title="Services")
        publish(services, cls.owner)
        cls.marketing = create_page(
            actor=cls.owner, parent=services, kind=PageKind.SERVICE, title="Marketing",
            slug="digital-marketing", service_key=ServiceKey.DIGITAL_MARKETING,
        )
        publish(cls.marketing, cls.owner)
        cls.video_page = create_page(
            actor=cls.owner, parent=cls.marketing, kind=PageKind.CAPABILITY, title="Video Marketing",
            slug="video-marketing", service_key=ServiceKey.DIGITAL_MARKETING,
        )
        publish(cls.video_page, cls.owner)

    def api(self, endpoint, **query):
        response = self.client.get(f"/api/v1/{endpoint}/", {"locale": "ps", **query},
                                   HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def publish_via_admin(self, record, fields, *, kind="page"):
        record.refresh_from_db()
        endpoint = (reverse("workspace_locale_settings", args=[record.brand_id, self.branch.page.locale.language_code])
                    if kind == "locale" else reverse("workspace_editor", args=[kind, record.pk]))
        payload = {**fields, "revision": record.latest_revision_id, "intent": "publish"}
        self.client.force_login(self.editor)
        self.assertNotContains(self.client.get(endpoint), 'value="publish"')
        self.assertEqual(self.client.post(endpoint, payload).status_code, 403)
        self.client.force_login(self.publisher)
        form = self.client.get(endpoint)
        self.assertContains(form, 'value="publish"')
        self.assertNotContains(form, "Submit for review")
        self.assertEqual(self.client.post(endpoint, payload).status_code, 302)
        record.refresh_from_db()
        self.assertEqual(record.live_revision_id, record.latest_revision_id)

    def test_admin_updates_capability_featured_video_home_and_navigation(self):
        private = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=private))
        upload = SimpleUploadedFile("demo.mp4", DEMO_VIDEO.read_bytes())
        asset = create_asset(self.owner, self.brand, "Synthetic marketing video", upload)
        demos = []
        for title in ("Old featured video", "New featured video"):
            demo = Demo.objects.create(branch=self.branch, title=title, live=False)
            save_draft(demo, self.owner, {"caption": title, "media_items": [{"assetId": asset.pk}]})
            publish(demo, self.owner)
            demos.append(demo)
        wrong_branch = Brand.objects.get(code="automex").branches.get()
        wrong_demo = Demo.objects.create(branch=wrong_branch, title="Automex only", live=False)
        save_draft(self.marketing, self.owner, {"media_slots": {"featuredVideo": [demos[0].pk]}})
        publish(self.marketing, self.owner)

        self.client.force_login(self.editor)
        add = reverse("workspace_add_translation", args=["page", "infinity", "ps"])
        self.assertContains(self.client.get(add), "Add page")
        seo_response = self.client.post(add, {
            "parent": self.marketing.pk, "kind": PageKind.CAPABILITY, "title": "SEO", "slug": "seo",
            "service_key": ServiceKey.DIGITAL_MARKETING,
        })
        self.assertEqual(seo_response.status_code, 302)
        seo = ContentPage.objects.get(brand=self.brand, slug="seo")
        edit = self.client.get(seo_response["Location"])
        self.assertContains(edit, "Save draft")
        self.assertContains(edit, 'dir="rtl"')
        self.assertEqual(self.client.post(seo_response["Location"], {
            "revision": seo.latest_revision_id, "title": "SEO", "slug": "seo", "summary": "Search overview",
        }).status_code, 302)
        self.publish_via_admin(seo, {"title": "SEO", "slug": "seo", "summary": "Search overview"})

        self.client.force_login(self.editor)
        market = self.marketing
        market.refresh_from_db()
        market_editor = reverse("workspace_editor", args=["page", market.pk])
        contents = self.client.get(market_editor)
        self.assertContains(contents, "Capability order")
        self.assertContains(contents, "New featured video")
        self.assertNotContains(contents, "Automex only")
        payload = {
            "revision": market.latest_revision_id, "title": "Marketing", "slug": "digital-marketing",
            f"position_{seo.pk}": 1, f"position_{self.video_page.pk}": 2,
        }
        wrong = self.client.post(market_editor, {**payload, "media_featuredVideo": wrong_demo.pk})
        self.assertContains(wrong, "Select a valid choice")
        self.assertEqual(self.client.post(market_editor, {**payload, "media_featuredVideo": demos[1].pk}).status_code, 302)
        market.refresh_from_db()
        preview = self.client.post(reverse("workspace_preview", args=[market.latest_revision_id]))
        token = parse_qs(urlsplit(preview.context["preview_url"]).query)["grant"][0]
        simulated_site = self.client.post("/api/v1/preview/", {"locale": "ps", "grant": token},
                                          content_type="application/json",
                                          HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
        self.assertIn("New featured video", simulated_site.json()["page"]["content"]["featuredVideo"]["caption"])
        path = "/ps/services/digital-marketing/"
        self.assertIn("Old featured video", self.api("page", path=path)["page"]["content"]["featuredVideo"]["caption"])
        self.publish_via_admin(market, {**payload, "media_featuredVideo": demos[1].pk})
        page = self.api("page", path=path)["page"]["content"]
        self.assertIn("New featured video", page["featuredVideo"]["caption"])
        self.assertEqual([item["title"] for item in page["capabilities"]], ["SEO", "Video Marketing"])

        self.client.force_login(self.editor)
        self.home.refresh_from_db()
        home_editor = reverse("workspace_editor", args=["page", self.home.pk])
        self.assertEqual(self.client.post(home_editor, {
            "revision": self.home.latest_revision_id, "title": "Infinity", "hero_heading": "نوې سرلیک",
        }).status_code, 302)
        settings_editor = reverse("workspace_locale_settings", args=["infinity", "ps"])
        self.assertContains(self.client.get(settings_editor), "Header navigation")
        links = {"header_links": dumps([{"label": "خدمتونه", "pageId": market.pk}]), "footer_links": "[]"}
        self.assertEqual(self.client.post(settings_editor, links).status_code, 302)
        locale_settings = LocaleSettings.objects.get(branch=self.branch)
        self.publish_via_admin(self.home, {"title": "Infinity", "hero_heading": "نوې سرلیک"})
        self.publish_via_admin(locale_settings, links, kind="locale")
        self.assertEqual(self.api("page", path="/ps/")["page"]["content"]["hero"]["heading"], "نوې سرلیک")
        self.assertEqual(self.api("site")["headerLinks"], [{"label": "خدمتونه", "path": path}])

    def test_locale_settings_sections_share_revision_and_keep_scoped_links(self):
        self.client.force_login(self.publisher)
        url = reverse("workspace_locale_settings", args=["infinity", "ps"])
        navigation, seo = f"{url}?section=navigation", f"{url}?section=seo"
        self.assertNotContains(self.client.get(navigation), 'name="seo_title"')
        page = self.client.get(seo)
        self.assertNotContains(page, 'name="header_links"')
        english = reverse("workspace_locale_settings", args=["infinity", "en"], query={"section": "seo"})
        self.assertContains(page, f'href="{english}"')
        self.assertContains(page, 'dir="rtl"')
        links = {"header_links": dumps([{"label": "خدمتونه", "pageId": self.marketing.pk}]), "footer_links": "[]"}
        self.assertRedirects(self.client.post(navigation, links), navigation)
        record = LocaleSettings.objects.get(branch=self.branch)
        initial = record.latest_revision_id
        invalid = self.client.post(navigation, {
            **links, "revision": initial,
            "header_links": dumps([{"label": "Other", "pageId": self.branch.page_id}]),
        })
        self.assertContains(invalid, "Select pages in the same brand and locale.")
        repeated = self.client.post(navigation, {
            **links, "revision": initial, "header_links": dumps([
                {"label": "Services", "pageId": self.marketing.pk},
                {"label": "Again", "pageId": self.marketing.pk},
            ]),
        })
        self.assertContains(repeated, "Choose each destination once per menu.")
        self.assertRedirects(self.client.post(seo, {
            "revision": initial, "seo_title": "Services | Infinity", "seo_description": "New description",
        }), seo)
        record.refresh_from_db()
        self.assertEqual(record.get_latest_revision_as_object().header_links, [
            {"label": "خدمتونه", "pageId": self.marketing.pk},
        ])
        stale = self.client.post(navigation, {**links, "revision": initial})
        self.assertContains(stale, "This draft has changed. Reload before saving.")
        self.assertRedirects(self.client.post(navigation, {
            **links, "revision": record.latest_revision_id, "intent": "publish",
        }), navigation)
        record.refresh_from_db()
        self.assertEqual(record.seo_title, "Services | Infinity")
        self.assertContains(self.client.get(seo), "data-publish-on-edit")
        action = reverse("workspace_editorial_action", args=["locale", record.pk, "restore"])
        self.assertRedirects(self.client.post(action, {"revision": initial, "section": "seo"}), seo)
        self.assertContains(self.client.get(seo), "Saved draft changes")

    def test_scoped_lists_states_read_only_configuration_and_recipients(self):
        self.client.force_login(self.editor)
        listing = reverse("workspace_records", args=["pages"])
        self.assertContains(self.client.get(listing), "Loading…")
        self.assertContains(self.client.get(listing, {"q": "missing"}), "No matching website pages")
        self.assertContains(self.client.get(reverse("workspace_records", args=["cases"])), "No case studies yet")
        self.assertEqual(self.client.get(listing, {"brand": "automex"}).status_code, 403)
        with patch("apps.content.admin_ui.views.listings.website_page_rows", side_effect=OperationalError):
            self.assertContains(self.client.get(listing), "Could not load website pages", status_code=503)
        brand_url = reverse("workspace_brand_details", args=["infinity"])
        self.assertContains(self.client.get(brand_url), "infinity-solutions.pro")
        self.assertContains(self.client.get(brand_url), "Dari")
        self.assertNotContains(self.client.get(brand_url), "notification recipients")
        recipients = reverse("workspace_recipients", args=["infinity"])
        self.assertEqual(self.client.get(recipients).status_code, 403)

        self.client.force_login(self.owner)
        self.assertContains(self.client.get(listing, {"brand": "automex"}), "No pages yet")
        form = self.client.get(recipients)
        self.assertContains(form, self.manager.get_full_name())
        self.assertContains(form, self.manager.email)
        self.assertContains(form, "0 selected")
        self.assertNotContains(form, self.editor.username)
        self.assertNotContains(form, self.other.username)
        self.assertEqual(self.client.post(recipients, {"recipients": [self.manager.pk]}).status_code, 302)
        self.assertTrue(NotificationRecipient.objects.filter(brand=self.brand, user=self.manager).exists())

    def test_website_pages_filters_and_prefilled_translation(self):
        base_branch = self.brand.branches.get(page__locale__language_code="prs")
        target_branch = self.brand.branches.get(page__locale__language_code="en")
        base_home = create_page(actor=self.owner, parent=base_branch.page, kind=PageKind.HOME, title="خانه")
        publish(base_home, self.owner)
        english_home = create_page(actor=self.owner, parent=target_branch.page, kind=PageKind.HOME,
                                   title="Home", translation=base_home)
        publish(english_home, self.owner)
        source = create_page(actor=self.owner, parent=base_home, kind=PageKind.ABOUT, title="درباره ما")
        publish(source, self.owner)

        self.client.force_login(self.editor)
        listing = reverse("workspace_records", args=["pages"])
        en_missing = {"locale": "en", "view": "missing"}
        result = self.client.get(listing, en_missing)
        self.assertContains(result, 'lang="prs">درباره ما')
        self.assertNotContains(result, "Video Marketing")
        row, = result.context["page_obj"].object_list
        self.assertEqual((row["locale"], row["status"], row["action"]), ("English", "Missing", "Create translation"))
        pashto_rows = self.client.get(listing, {"locale": "ps", "view": "missing"}).context["page_obj"].object_list
        self.assertEqual({row["action"] for row in pashto_rows}, {"Open unlinked page", "Translate parent first"})

        form = self.client.get(row["url"]).context["form"]
        self.assertEqual(form.initial["translation"], source.pk)
        self.assertEqual(form.initial["parent"], english_home.pk)
        self.assertTrue(all(form.fields[name].disabled for name in ("kind", "parent", "translation")))
        invalid = self.client.post(row["url"], {"kind": PageKind.CONTACT, "title": "Wrong translation type"})
        self.assertIn("kind", invalid.context["form"].errors)
        payload = {"parent": english_home.pk, "kind": PageKind.ABOUT, "translation": source.pk, "title": "About us"}
        created = self.client.post(row["url"], payload)
        self.assertEqual(created.status_code, 302)
        counterpart = ContentPage.objects.get(translation_key=source.translation_key, locale=target_branch.page.locale)
        self.assertFalse(counterpart.live)
        self.assertRedirects(self.client.get(row["url"]), created["Location"])
        self.assertContains(self.client.post(row["url"], payload), "A translation already exists")

        draft = self.client.get(listing, {**en_missing, "status": "Draft", "q": "ABOUT"})
        row, = draft.context["page_obj"].object_list
        self.assertEqual((row["title"], row["status"], row["url"]), ("About us", "Draft", created["Location"]))
        review = self.client.get(listing, {**en_missing, "status": "In review"})
        self.assertContains(review, "About us")
        self.publish_via_admin(counterpart, {"title": "About us"})
        self.client.force_login(self.editor)
        self.assertContains(self.client.get(listing, en_missing), "No matching website pages")
        self.assertContains(self.client.get(listing, {"locale": "en", "status": "Published"}), "About us")
        self.assertEqual(self.client.get(listing, {"brand": "automex"}).status_code, 403)

    def test_page_quick_actions_follow_brand_role_and_displayed_revision(self):
        listing = reverse("workspace_records", args=["pages"])
        filters = {"brand": "infinity", "kind": PageKind.CAPABILITY, "locale": "ps"}
        page = self.video_page
        editor_url = reverse("workspace_editor", args=["page", page.pk], query={**filters, "source": "pages"})

        publish_url = reverse("workspace_editorial_action", args=["page", page.pk, "publish"])
        unpublish_url = reverse("workspace_editorial_action", args=["page", page.pk, "unpublish"])

        def act(action, revision):
            url = reverse("workspace_editorial_action", args=["page", page.pk, action], query=filters)
            return self.client.post(url, {"revision": revision, "source": "pages"})

        self.client.force_login(self.owner)
        result = self.client.get(listing, filters)
        self.assertEqual([row["id"] for row in result.context["page_obj"]], [page.pk])
        for label in ("Create draft", "Unpublish", "Delete permanently"):
            self.assertContains(result, label)
        self.assertNotContains(result, publish_url)
        page.refresh_from_db()
        live = page.live_revision_id
        self.assertRedirects(act("draft", live), editor_url)
        page.refresh_from_db()
        draft = page.latest_revision_id
        self.assertNotEqual(draft, live)
        self.assertEqual(page.live_revision_id, live)
        self.assertContains(self.client.get(listing, filters), publish_url)
        self.assertEqual(act("publish", live).status_code, 302)
        page.refresh_from_db()
        self.assertEqual(page.live_revision_id, live)

        self.client.force_login(self.editor)
        result = self.client.get(listing, filters)
        for label in ("Delete permanently", publish_url, unpublish_url):
            self.assertNotContains(result, label)
        self.assertEqual(act("publish", draft).status_code, 403)
        self.client.force_login(self.publisher)
        self.assertRedirects(act("publish", draft), reverse("workspace_records", args=["pages"], query=filters))
        self.assertEqual(act("unpublish", live).status_code, 302)
        page.refresh_from_db()
        self.assertTrue(page.live)
        self.assertEqual(page.live_revision_id, draft)
        self.assertEqual(act("unpublish", draft).status_code, 302)
        page.refresh_from_db()
        self.assertFalse(page.live)
        self.assertNotContains(self.client.get(listing, filters), unpublish_url)

    def test_service_row_actions_target_the_selected_language_and_revision(self):
        page = self.marketing
        branch = self.brand.branches.get(page__locale__language_code="en")
        home = create_page(actor=self.owner, parent=branch.page, kind=PageKind.HOME, title="Infinity")
        publish(home, self.owner)
        directory = create_page(actor=self.owner, parent=home, kind=PageKind.SERVICES, title="Services")
        publish(directory, self.owner)
        english = create_page(actor=self.owner, parent=directory, kind=PageKind.SERVICE, title="Marketing",
                              slug="digital-marketing", service_key=page.service_key)
        publish(english, self.owner)
        english.refresh_from_db()
        english_live = english.live_revision_id
        page.refresh_from_db()
        live = page.live_revision_id
        filters = {"brand": "infinity", "locale": "ps", "q": "Marketing"}
        listing = reverse("workspace_records", args=["services"], query=filters)
        delete = reverse("workspace_editorial_delete", args=["page", page.pk], query={**filters, "source": "services"})

        def act(action, revision):
            endpoint = reverse("workspace_editorial_action", args=["page", page.pk, action], query=filters)
            return self.client.post(endpoint, {"source": "services", "revision": revision})

        self.client.force_login(self.owner)
        result = self.client.get(listing)
        self.assertContains(result, "Create draft</button>")
        self.assertContains(result, "Unpublish</button>")
        self.assertNotContains(result, "> Publish</button>")
        confirmation = self.client.get(delete)
        self.assertEqual(confirmation.context["back"], listing)
        self.assertContains(confirmation, self.video_page.title)
        self.client.force_login(self.editor)
        result = self.client.get(listing)
        self.assertNotContains(result, "Unpublish</button>")
        self.assertNotContains(result, "Delete permanently")
        self.assertEqual(self.client.get(delete).status_code, 403)
        self.assertRedirects(act("draft", live), listing)
        page.refresh_from_db()
        draft = page.latest_revision_id
        self.assertNotEqual(draft, live)
        self.assertEqual(page.live_revision_id, live)
        self.assertEqual(act("publish", draft).status_code, 403)

        self.client.force_login(self.publisher)
        self.assertContains(self.client.get(listing), "Publish</button>")
        self.assertRedirects(act("publish", live), listing)
        page.refresh_from_db()
        self.assertEqual(page.live_revision_id, live)
        self.assertRedirects(act("publish", draft), listing)
        self.assertRedirects(act("unpublish", draft), listing)
        page.refresh_from_db()
        english.refresh_from_db()
        self.assertFalse(page.live)
        self.assertTrue(english.live)
        self.assertEqual(english.live_revision_id, english_live)

    def test_demo_list_dialog_and_publishing_actions(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        asset = create_asset(self.owner, self.brand, "Clip", SimpleUploadedFile("demo.mp4", DEMO_VIDEO.read_bytes()))
        demo = Demo.objects.create(branch=self.branch, title="Example", live=False)
        save_draft(demo, self.editor, {"caption": "Demo caption", "media_items": [{"assetId": asset.pk}]})
        listing = reverse("workspace_records", args=["demos"])
        filters = {"q": "Example", "brand": "infinity"}
        destination = reverse("workspace_records", args=["demos"], query=filters)

        def action(name):
            return reverse("workspace_editorial_action", args=["demo", demo.pk, name], query=filters)

        def act(name, revision):
            return self.client.post(action(name), {"source": "demos", "revision": revision})

        self.client.force_login(self.publisher)
        result = self.client.get(listing, filters)
        self.assertNotContains(result, 'id="demo-detail-title"')
        self.assertContains(result, "Publish</button>")
        details = self.client.get(listing, {**filters, "demo": demo.pk})
        self.assertContains(details, 'aria-labelledby="demo-detail-title"')
        self.assertContains(details, "Demo caption")
        demo.refresh_from_db()
        live = demo.latest_revision_id
        self.assertRedirects(act("publish", live), destination)
        self.client.force_login(self.editor)
        self.assertContains(self.client.get(listing, filters), "Create draft</button>")
        self.assertRedirects(act("draft", live), destination)
        demo.refresh_from_db()
        self.assertNotEqual(demo.latest_revision_id, live)
        self.assertEqual(demo.live_revision_id, live)
        self.assertNotContains(self.client.get(listing, filters), "Unpublish</button>")
        self.assertEqual(act("publish", demo.latest_revision_id).status_code, 403)
        self.client.force_login(self.publisher)
        self.assertRedirects(act("publish", live), destination)
        demo.refresh_from_db()
        self.assertEqual(demo.live_revision_id, live)
        self.assertRedirects(act("unpublish", live), destination)
        demo.refresh_from_db()
        self.assertFalse(demo.live)

    def test_demo_editor_accepts_multiple_new_media_slots_in_one_draft(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        asset = create_asset(self.owner, self.brand, "Clip", SimpleUploadedFile("demo.mp4", DEMO_VIDEO.read_bytes()))
        demo = Demo.objects.create(branch=self.branch, title="Example", live=False)
        save_draft(demo, self.owner, {"caption": "Demo caption", "media_items": [{"assetId": asset.pk}]})
        publish(demo, self.owner)
        demo.refresh_from_db()
        live = demo.live_revision_id
        editor_url = reverse("workspace_editor", args=["demo", demo.pk])
        self.client.force_login(self.editor)
        response = self.client.get(editor_url)
        self.assertContains(response, "Demo media")
        self.assertContains(response, 'dir="rtl"')
        data = {"title": demo.title, "caption": demo.caption, "origin": demo.origin, "revision": live,
                "asset_0": "", "asset_1": asset.pk, "asset_2": asset.pk, "asset_2_speech": "on"}
        invalid = self.client.post(editor_url, {**data, "asset_2": 999999})
        self.assertContains(invalid, 'href="#id_asset_2"')
        self.assertRedirects(self.client.post(editor_url, data), editor_url)
        demo.refresh_from_db()
        draft = demo.get_latest_revision_as_object()
        self.assertEqual(demo.live_revision_id, live)
        self.assertEqual(len(demo.media_items), 1)
        self.assertEqual([item["assetId"] for item in draft.media_items], [asset.pk, asset.pk])
        self.assertEqual([item["speech"] for item in draft.media_items], [False, True])

    def test_demo_publishing_card_and_paginated_history_follow_brand_roles(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        asset = create_asset(self.owner, self.brand, "Clip", SimpleUploadedFile("demo.mp4", DEMO_VIDEO.read_bytes()))
        demo = Demo.objects.create(branch=self.branch, title="Demo with history", live=False)
        for index in range(6):
            save_draft(demo, self.owner, {"caption": f"Caption {index}", "media_items": [{"assetId": asset.pk}]})
        publish(demo, self.owner)
        demo.refresh_from_db()
        live_revision = demo.live_revision_id
        save_draft(self.marketing, self.owner, {"media_slots": {"featuredVideo": [demo.pk]}})
        editor_url = reverse("workspace_editor", args=["demo", demo.pk])
        history_url = reverse("workspace_demo_history", args=[demo.pk])

        self.client.force_login(self.owner)
        editor = self.client.get(editor_url)
        self.assertContains(editor, "hidden data-publish-on-edit")
        self.assertContains(editor, 'aria-label="More demo actions"')
        self.assertContains(editor, 'id="demo-preview-dialog"')
        self.assertContains(editor, "Delete permanently")
        self.assertContains(editor, history_url + "?page=2")
        self.assertEqual(len(editor.context["events"]), 5)

        self.client.force_login(self.editor)
        editor = self.client.get(editor_url)
        self.assertNotContains(editor, 'value="publish"')
        self.assertNotContains(editor, "Delete permanently")
        older = self.client.get(history_url, {"page": 2})
        self.assertContains(older, "Restore to draft")
        self.assertContains(older, editor_url)
        revision = older.context["events"][0].revision_id
        restore_url = reverse("workspace_editorial_action", args=["demo", demo.pk, "restore"])
        self.assertRedirects(self.client.post(restore_url, {"revision": revision}), editor_url)
        demo.refresh_from_db()
        self.assertEqual(demo.live_revision_id, live_revision)
        self.assertNotEqual(demo.latest_revision_id, live_revision)

        self.client.force_login(self.other)
        self.assertEqual(self.client.get(history_url).status_code, 403)

    def test_page_history_shows_five_and_scopes_older_actions(self):
        page = self.video_page
        for index in range(6):
            save_draft(page, self.owner, {"summary": f"Version {index}"})
        self.client.force_login(self.editor)
        editor = self.client.get(reverse("workspace_editor", args=["page", page.pk]))
        events = editor.context["events"]
        self.assertEqual(len(events), 5)
        url = reverse("workspace_page_history", args=[page.pk])
        self.assertContains(editor, url + "?page=2")
        older = self.client.get(url, {"page": 2}).context["events"]
        self.assertTrue(older)
        self.assertGreater(events[-1].pk, older[0].pk)
        self.assertContains(self.client.get(url), "Restore to draft")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_website_pages_pagination_keeps_the_search_and_language(self):
        for index in range(22):
            create_page(actor=self.owner, parent=self.marketing, kind=PageKind.CAPABILITY,
                        title=f"Sample capability {index}", slug=f"sample-{index}",
                        service_key=ServiceKey.DIGITAL_MARKETING)
        self.client.force_login(self.editor)
        listing = reverse("workspace_records", args=["pages"])
        response = self.client.get(listing, {"locale": "ps", "q": "sample", "status": "Draft"})
        self.assertEqual(len(response.context["page_obj"]), 20)
        self.assertContains(response, "Showing 1–20 of 22 page records")
        self.assertContains(response, "locale=ps&amp;q=sample&amp;status=Draft&amp;page=2")
        second = self.client.get(listing, {"locale": "ps", "q": "sample", "status": "Draft", "page": "2"})
        self.assertEqual(len(second.context["page_obj"]), 2)
        self.assertContains(second, "Showing 21–22 of 22 page records")

    def test_add_page_form_keeps_scope_and_associates_validation_errors(self):
        self.client.force_login(self.editor)
        add = reverse("workspace_add_translation", args=["page", "infinity", "ps"])
        self.assertContains(self.client.get(add), "Parent page")
        self.assertContains(self.client.get(add), "Create draft")
        self.assertEqual(self.client.get(reverse("workspace_add", args=["page", "automex"])).status_code, 403)

        invalid = self.client.post(add, {"kind": PageKind.SERVICE, "parent": self.home.pk, "title": "New page"})
        self.assertContains(invalid, 'data-form-errors role="alert"')
        for field in ("parent", "slug", "service_key"):
            self.assertIn(field, invalid.context["form"].errors)
            self.assertContains(invalid, f'href="#id_{field}"')
        self.assertContains(invalid, 'aria-describedby="id_slug_helptext id_slug_error"')
        self.assertContains(invalid, "New page")

        response = self.client.post(add, {"kind": PageKind.PRIVACY, "parent": self.home.pk, "title": "محرمیت"})
        self.assertEqual(response.status_code, 302)
        draft = ContentPage.objects.get(brand=self.brand, kind=PageKind.PRIVACY, locale=self.branch.page.locale)
        self.assertFalse(draft.live)
        self.assertRedirects(response, reverse("workspace_editor", args=["page", draft.pk]))

        self.client.force_login(self.owner)
        automex = self.client.get(reverse("workspace_add", args=["page", "automex"]))
        self.assertTrue(automex.context["form"]["translation"].is_hidden)

    def test_lists_show_the_editorial_revision_while_live_content_stays_public(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        asset = create_asset(self.owner, self.brand, "Synthetic clip", SimpleUploadedFile("demo.mp4", DEMO_VIDEO.read_bytes()))
        demo = Demo.objects.create(branch=self.branch, title="Old demo title", live=False)
        save_draft(demo, self.editor, {"title": "New demo title", "caption": "Draft caption",
                                      "media_items": [{"assetId": asset.pk}]})
        save_draft(self.marketing, self.editor, {"title": "New service title", "media_slots": {"featuredVideo": [demo.pk]}})
        work = create_page(actor=self.owner, parent=self.home, kind=PageKind.WORK, title="Work")
        case = create_page(actor=self.owner, parent=work, kind=PageKind.CASE_STUDY, title="Sample", slug="sample")
        save_draft(case, self.editor, {"title": "New case title", "case_is_demo": False,
                                      "related_service_keys": [ServiceKey.DIGITAL_MARKETING.value]})

        self.client.force_login(self.editor)
        demos = self.client.get(reverse("workspace_records", args=["demos"]), {"q": "New demo", "kind": "video"})
        self.assertContains(demos, "Draft caption")
        self.assertContains(demos, "New service title")
        self.assertContains(demos, "Draft")
        cases = self.client.get(reverse("workspace_records", args=["cases"]),
                                {"q": "New case", "service": ServiceKey.DIGITAL_MARKETING})
        self.assertContains(cases, "Awaiting permission")
        for listing in ("pages", "services"):
            response = self.client.get(reverse("workspace_records", args=[listing]), {"q": "New service", "status": "Draft"})
            self.assertContains(response, "Older version is live")
        live = self.api("page", path="/ps/services/digital-marketing/")
        self.assertEqual(live["page"]["title"], "Marketing")

    def test_case_study_details_actions_and_gallery_follow_current_revision(self):
        work = create_page(actor=self.owner, parent=self.home, kind=PageKind.WORK, title="Work")
        publish(work, self.owner)
        case = create_page(actor=self.owner, parent=work, kind=PageKind.CASE_STUDY, title="Example project")
        first = Demo.objects.create(branch=self.branch, title="Z first", live=False)
        second = Demo.objects.create(branch=self.branch, title="A second", live=False)
        publish(case, self.owner)
        case.refresh_from_db()
        previous_live = case.live_revision_id

        filters = {"brand": "infinity", "locale": "ps", "q": "Example"}
        listing = reverse("workspace_records", args=["cases"], query=filters)
        draft = reverse("workspace_editorial_action", args=["page", case.pk, "draft"], query=filters)
        editor = reverse("workspace_editor", args=["page", case.pk], query={**filters, "source": "cases"})
        self.client.force_login(self.editor)
        response = self.client.get(listing)
        self.assertContains(response, "View details")
        self.assertContains(response, "Create draft")
        self.assertNotContains(response, "Unpublish")
        details = self.client.get(reverse("workspace_records", args=["cases"], query={**filters, "case": case.pk}))
        self.assertContains(details, 'aria-labelledby="case-detail-title"')
        self.assertContains(details, "Sample demo")
        self.assertRedirects(self.client.post(draft, {"source": "cases", "revision": previous_live}), listing)
        case.refresh_from_db()
        self.assertNotEqual(case.latest_revision_id, previous_live)
        save = {"title": case.title, "slug": case.slug, "case_is_demo": "on", "media_media": [first.pk, second.pk]}
        save_draft(case, self.editor, {"media_slots": {"media": [first.pk, second.pk]}})
        case.refresh_from_db()
        response = self.client.get(editor)
        self.assertContains(response, "Case study media")
        self.assertEqual(response.context["return_url"], listing)
        self.assertRedirects(self.client.post(editor, {**save, "revision": case.latest_revision_id}), editor)
        case.refresh_from_db()
        self.assertEqual(case.get_latest_revision_as_object().media_slots["media"], [first.pk, second.pk])
        self.assertEqual(case.live_revision_id, previous_live)
        self.client.force_login(self.publisher)
        self.assertContains(self.client.get(listing), "Publish</button>")
        self.assertContains(self.client.get(listing), "Unpublish</button>")

    def test_service_order_requires_approval_and_reaches_home_and_services(self):
        directory = self.marketing.get_parent().specific
        web = create_page(actor=self.owner, parent=directory, kind=PageKind.SERVICE, title="Web",
                          slug="web", service_key=ServiceKey.WEB)
        publish(web, self.owner)
        expected = [ServiceKey.DIGITAL_MARKETING, ServiceKey.WEB]

        def public_order():
            home = self.api("page", path="/ps/")["page"]["content"]["services"]["items"]
            services = self.api("page", path="/ps/services/")["page"]["content"]["items"]
            return [[item["serviceKey"] for item in records] for records in (home, services)]

        self.assertEqual(public_order(), [expected, expected])
        self.client.force_login(self.editor)
        listing = reverse("workspace_records", args=["services"])
        editor = reverse("workspace_editor", args=["page", directory.pk])
        self.assertContains(self.client.get(listing, {"locale": "ps"}), f'{editor}#service-order')
        position = {f"position_{self.marketing.pk}": 2, f"position_{web.pk}": 1}
        payload = {"title": directory.title, "revision": directory.latest_revision_id, **position}
        invalid = {**payload, f"position_{self.marketing.pk}": 1}
        self.assertContains(self.client.post(editor, invalid), "Choose a distinct number")
        self.assertEqual(self.client.post(editor, payload).status_code, 302)
        directory.refresh_from_db()
        self.assertEqual(public_order(), [expected, expected])
        preview = self.client.post(reverse("workspace_preview", args=[directory.latest_revision_id]))
        grant = parse_qs(urlsplit(preview.context["preview_url"]).query)["grant"][0]
        draft = self.client.post("/api/v1/preview/", {"locale": "ps", "grant": grant},
                                 content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
        self.assertEqual([item["serviceKey"] for item in draft.json()["page"]["content"]["items"]], expected[::-1])
        self.publish_via_admin(directory, payload)
        self.assertEqual(public_order(), [expected[::-1], expected[::-1]])

    def test_capability_creation_inherits_service_and_rejects_unrelated_parents(self):
        self.client.force_login(self.editor)
        add = reverse("workspace_add_translation", args=["page", "infinity", "ps"])
        response = self.client.get(add, {"capability_of": self.marketing.pk})
        self.assertContains(response, 'data-parent-types="capability"')
        self.assertContains(response, 'data-parent-service="digital-marketing"')
        payload = {"kind": PageKind.CAPABILITY, "title": "Synthetic capability", "slug": "synthetic-capability"}
        invalid = self.client.post(add, {**payload, "parent": self.home.pk})
        self.assertIn("parent", invalid.context["form"].errors)
        result = self.client.post(add, {**payload, "parent": self.marketing.pk, "service_key": ServiceKey.WEB})
        self.assertEqual(result.status_code, 302)
        child = ContentPage.objects.get(brand=self.brand, slug="synthetic-capability")
        self.assertEqual(child.service_key, self.marketing.service_key)
        self.assertEqual(child.get_parent().pk, self.marketing.pk)

    def test_rich_text_round_trips_and_limits_page_links_to_the_current_locale(self):
        self.client.force_login(self.editor)
        page = self.video_page
        editor = reverse("workspace_editor", args=["page", page.pk])
        body = '<h2>سرلیک</h2><p><b>Bold</b> <a href="https://example.test/">External</a> '
        body += f'<a linktype="page" id="{self.marketing.pk}">Marketing</a></p><ul><li>List</li></ul>'
        save_draft(page, self.editor, {"body": body})
        page.refresh_from_db()
        response = self.client.get(editor)
        self.assertContains(response, "data-draftail-input")
        self.assertContains(response, 'data-copy-direction="rtl"')
        self.assertContains(response, 'data-path="/ps/services/digital-marketing/"')
        widget = response.context["form"].fields["body"].widget
        payload = {"revision": page.latest_revision_id, "title": page.title, "slug": page.slug}
        invalid = self.client.post(editor, {**payload, "body": "invalid"})
        self.assertIn("body", invalid.context["form"].errors)

        english = self.brand.branches.get(page__locale__language_code="en")
        other = create_page(actor=self.owner, parent=english.page, kind=PageKind.HOME, title="Other language")
        unrelated = widget.format_value(f'<p><a linktype="page" id="{other.pk}">Other language</a></p>')
        wrong_locale = self.client.post(editor, {**payload, "body": unrelated})
        self.assertContains(wrong_locale, "Select pages in the same brand and locale.")
        self.assertNotContains(wrong_locale, 'data-path="/en/"')
        self.assertEqual(self.client.post(editor, {**payload, "body": widget.format_value(body)}).status_code, 302)
        page.refresh_from_db()
        html = page.get_latest_revision_as_object().body
        for part in ("سرلیک", "<b>Bold</b>", 'href="https://example.test/"', f'linktype="page" id="{self.marketing.pk}"',
                     "<ul>", "List"):
            self.assertIn(part, html)
