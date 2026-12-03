from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image
from wagtail.models import Page, Revision

from apps.brands.models import Brand, Role
from apps.brands.staff import save_staff
from apps.content.catalog import ServiceKey
from apps.content.media import create_asset
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings, MediaAsset, PageKind, PendingMediaDeletion
from apps.content.pages import create_page
from apps.content.previews import issue_grant
from apps.content.publishing import Action, history, restore, save_draft

from tests.admin.test_brands import TOKENS
from tests.content.test_media import DEMO_VIDEO
from tests.content.test_publishing import publish


@override_settings(FRONTEND_TOKENS=TOKENS, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ContentDeletionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("deletion-owner", "", "fixture-owner")
        cls.publisher = save_staff(actor=cls.owner, account=None, assignments={("infinity", Role.PUBLISHER)}, data={
            "email": "deletion-publisher@example.test", "first_name": "Test", "last_name": "Publisher",
            "is_active": True, "temporary_password": "fixture-publisher-password",
        })
        cls.infinity = Brand.objects.get(pk="infinity")
        cls.automex = Brand.objects.get(pk="automex")
        cls.trees = {}
        for brand, locale in [(cls.infinity, "prs"), (cls.infinity, "ps"), (cls.automex, "en")]:
            branch = brand.branches.get(page__locale__language_code=locale)
            parents = cls.trees.get("prs", ()) if locale == "ps" else ()
            records = []
            parent = branch.page
            for index, (kind, slug) in enumerate([
                (PageKind.HOME, "home"), (PageKind.SERVICES, "services"),
                (PageKind.SERVICE, "marketing"), (PageKind.CAPABILITY, "seo"),
            ]):
                service = ServiceKey.DIGITAL_MARKETING if kind in (PageKind.SERVICE, PageKind.CAPABILITY) else ""
                parent = create_page(actor=cls.owner, parent=parent, kind=kind, title=slug.title(), slug=slug,
                                     service_key=service, translation=parents[index] if parents else None)
                publish(parent, cls.owner)
                records.append(parent)
            cls.trees[locale] = records

    def url(self, kind, record):
        return reverse("workspace_editorial_delete", args=[kind, record.pk])

    def confirm(self, kind, record, *, status=302):
        url = self.url(kind, record)
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        result = self.client.post(url, {"confirmation": page.context["confirmation"]})
        self.assertEqual(result.status_code, status, result.context["error"] if result.status_code == 409 else result)
        return result

    def api(self, path, *, locale="ps", brand="infinity"):
        return self.client.get(path, {"locale": locale},
                               headers={"Authorization": f"Bearer {TOKENS[brand]}"})

    def test_confirmed_service_subtree_cleans_links_and_preserves_translations(self):
        home, directory, service, child = self.trees["ps"]
        branch = self.infinity.branches.get(page__locale__language_code="ps")
        localized = LocaleSettings.objects.create(branch=branch, live=False)
        link = {"label": "Search", "pageId": child.pk}
        navigation = save_draft(localized, self.owner, {"header_links": [link], "footer_links": [link]})
        publish(localized, self.owner)
        home_draft = save_draft(home, self.owner, {"home_sections": {"hero": {"action": link}}})
        publish(home, self.owner)
        directory_draft = save_draft(directory, self.owner, {
            "service_order": [service.service_key], "body": f'<p><a linktype="page" id="{child.pk}">Search</a></p>',
        })
        publish(directory, self.owner)
        save_draft(service, self.owner, {"slug": "renamed"})
        publish(service, self.owner)
        target_revision = child.revisions.first()
        raw, _ = issue_grant(self.owner, target_revision)

        url = self.url("page", service)
        self.client.force_login(self.publisher)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("workspace_editor", args=["page", service.pk])),
                               "Delete permanently")
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        confirmation = client.get(url)
        self.assertContains(confirmation, "Pashto")
        self.assertContains(confirmation, child.title)
        token = confirmation.context["confirmation"]
        self.assertEqual(client.post(url, {"confirmation": token}).status_code, 403)
        extra = create_page(actor=self.owner, parent=service, kind=PageKind.CAPABILITY, title="Another capability",
                            slug="another", service_key=ServiceKey.DIGITAL_MARKETING)
        csrf = client.cookies["csrftoken"].value
        outdated = client.post(url, {"confirmation": token, "csrfmiddlewaretoken": csrf})
        self.assertContains(outdated, "Review the list and confirm again", status_code=409)
        self.assertTrue(Page.objects.filter(pk=child.pk).exists())
        confirmed = client.post(url, {"confirmation": outdated.context["confirmation"], "csrfmiddlewaretoken": csrf})
        self.assertEqual(confirmed.status_code, 302)

        self.assertFalse(Page.objects.filter(pk__in=[service.pk, child.pk, extra.pk]).exists())
        self.assertFalse(Revision.objects.filter(pk=target_revision.pk).exists())
        for kept in (*self.trees["prs"], *self.trees["en"], home, directory):
            self.assertTrue(ContentPage.objects.filter(pk=kept.pk).exists())
        for previous in ("/ps/services/marketing/", "/ps/services/marketing/seo/", "/ps/services/renamed/"):
            result = self.client.get("/api/v1/page/", {"locale": "ps", "path": previous},
                                     headers={"Authorization": f"Bearer {TOKENS['infinity']}"})
            self.assertEqual(result.status_code, 404)
        self.assertEqual(self.api("/api/v1/site/").json()["headerLinks"], [])
        self.assertEqual(self.client.post("/api/v1/preview/", {"locale": "ps", "grant": raw},
                         content_type="application/json", headers={"Authorization": f"Bearer {TOKENS['infinity']}"}).status_code, 403)
        for revision in (navigation, home_draft, directory_draft):
            revision.refresh_from_db()
        self.assertEqual(navigation.as_object().footer_links, [])
        self.assertIsNone(home_draft.as_object().home_sections["hero"]["action"])
        self.assertEqual(directory_draft.as_object().body, "<p>Search</p>")
        self.assertEqual(directory_draft.as_object().service_order, [])
        self.assertEqual(history(service).get().action, Action.DELETED)

    def image(self, brand, title):
        data = BytesIO()
        Image.new("RGB", (12, 12), "#143970").save(data, format="PNG")
        return create_asset(self.owner, brand, title, SimpleUploadedFile("sample.png", data.getvalue()))

    def test_delete_in_use_media_unlinks_hero_poster_and_required_captions(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        photo = self.image(self.infinity, "Sample poster")
        video = create_asset(self.owner, self.infinity, "Sample video",
                             SimpleUploadedFile("sample.mp4", DEMO_VIDEO.read_bytes()))
        captions = create_asset(self.owner, self.infinity, "Sample captions",
                                SimpleUploadedFile("sample.vtt", b"WEBVTT\n\n00:00.000 --> 00:01.000\nText\n"))
        other_photo = self.image(self.automex, "Other brand image")
        branch = self.infinity.branches.get(page__locale__language_code="ps")
        demo = Demo.objects.create(branch=branch, title="Sample work", live=False)
        save_draft(demo, self.owner, {"caption": "Sample", "media_items": [{
            "assetId": video.pk, "speech": True, "posterId": photo.pk,
            "tracks": [{"assetId": captions.pk, "locale": "en", "label": "English"}],
        }]})
        publish(demo, self.owner)
        hero = Demo.objects.create(branch=branch, title="Sample hero", live=False)
        save_draft(hero, self.owner, {"caption": "Hero", "media_items": [{"assetId": photo.pk, "alt": "Sample"}]})
        publish(hero, self.owner)
        history_demo = Demo.objects.create(branch=branch, title="Previously used", live=False)
        older = save_draft(history_demo, self.owner, {"media_items": [{"assetId": photo.pk, "alt": "Sample"}]})
        save_draft(history_demo, self.owner, {"media_items": []})
        child = self.trees["ps"][-1]
        page_revision = save_draft(child, self.owner, {"media_slots": {"demos": [demo.pk], "hero": [hero.pk]}})
        publish(child, self.owner)
        page = self.client.get("/api/v1/page/", {"locale": "ps", "path": "/ps/services/marketing/seo/"},
                               headers={"Authorization": f"Bearer {TOKENS['infinity']}"})
        asset_url = "/api/v1" + page.json()["page"]["content"]["demos"][0]["media"][0]["url"]
        self.assertEqual(self.api(asset_url).status_code, 200)

        self.client.force_login(self.owner)
        library = self.client.get(reverse("workspace_records", args=["media"]), {"brand": "infinity", "kind": "video"})
        self.assertContains(library, self.url("media", video))
        self.delete_asset_and_check_files(photo)
        self.assertEqual(self.api(asset_url).status_code, 200)
        demo.refresh_from_db()
        self.assertTrue(demo.live)
        self.assertNotIn("posterId", demo.media_items[0])
        hero.refresh_from_db()
        self.assertFalse(hero.live)
        self.assertEqual(hero.get_latest_revision_as_object().media_items, [])
        page_revision.refresh_from_db()
        self.assertEqual(page_revision.as_object().media_slots, {"demos": [demo.pk]})

        self.delete_asset_and_check_files(captions)
        demo.refresh_from_db()
        self.assertFalse(demo.live)
        self.assertEqual(self.api(asset_url).status_code, 404)
        page_revision.refresh_from_db()
        self.assertEqual(page_revision.as_object().media_slots, {})
        self.assertTrue(MediaAsset.objects.filter(pk=video.pk).exists())
        self.confirm("demo", demo)
        self.assertFalse(Demo.objects.filter(pk=demo.pk).exists())
        self.delete_asset_and_check_files(video)
        self.assertFalse(PendingMediaDeletion.objects.exists())
        self.assertTrue(other_photo.original.storage.exists(other_photo.original.name))
        self.assertEqual(restore(history_demo, self.owner, older.pk).as_object().media_items, [])

    def delete_asset_and_check_files(self, asset):
        stored = [(field.storage, field.name) for field in (asset.original, asset.rendition) if field]
        with self.captureOnCommitCallbacks(execute=True):
            self.confirm("media", asset)
        self.assertFalse(MediaAsset.objects.filter(pk=asset.pk).exists())
        self.assertTrue(all(not storage.exists(name) for storage, name in stored))

    def test_deleting_a_featured_video_keeps_other_media_in_the_demo(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        photo = self.image(self.infinity, "Remaining image")
        video = create_asset(self.owner, self.infinity, "Linked video",
                             SimpleUploadedFile("sample.mp4", DEMO_VIDEO.read_bytes()))
        branch = self.infinity.branches.get(page__locale__language_code="ps")
        demo = Demo.objects.create(branch=branch, title="Mixed demo", live=False)
        save_draft(demo, self.owner, {"caption": "Mixed demo", "media_items": [
            {"assetId": video.pk}, {"assetId": photo.pk, "alt": "Remaining image"},
        ]})
        publish(demo, self.owner)
        service = self.trees["ps"][2]
        save_draft(service, self.owner, {"media_slots": {"featuredVideo": [demo.pk], "hero": [demo.pk]}})
        publish(service, self.owner)
        self.client.force_login(self.owner)
        self.delete_asset_and_check_files(video)
        demo.refresh_from_db()
        service.refresh_from_db()
        self.assertTrue(demo.live)
        self.assertEqual(demo.media_items, [{"assetId": photo.pk, "alt": "Remaining image"}])
        self.assertEqual(service.media_slots, {"hero": [demo.pk]})
        self.assertEqual(service.get_latest_revision_as_object().media_slots, service.media_slots)

    def test_logo_dependency_case_settings_and_retryable_storage_error(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        photo = self.image(self.automex, "Sample site logo")
        settings = BrandSettings.objects.create(brand=self.automex, site_name="Automex", live=False)
        historical = save_draft(settings, self.owner, {"logo_asset_id": photo.pk})
        publish(settings, self.owner)
        home = self.trees["en"][0]
        work = create_page(actor=self.owner, parent=home, kind=PageKind.WORK, title="Work")
        case = create_page(actor=self.owner, parent=work, kind=PageKind.CASE_STUDY, title="Case", slug="case")
        self.client.force_login(self.owner)
        self.confirm("page", case)
        self.assertTrue(Page.objects.filter(pk=work.pk).exists())
        with (
            patch.object(photo.original.storage, "delete", side_effect=OSError),
            self.assertLogs("apps.content.deletion", level="WARNING"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.confirm("media", photo)
        self.assertEqual(PendingMediaDeletion.objects.count(), 1)
        self.assertFalse(MediaAsset.objects.filter(pk=photo.pk).exists())
        settings.refresh_from_db()
        self.assertTrue(settings.live)
        self.assertIsNone(settings.logo_asset_id)
        historical.refresh_from_db()
        self.assertIsNone(historical.as_object().logo_asset_id)
        call_command("purge_deleted_media", stdout=StringIO())
        self.assertFalse(PendingMediaDeletion.objects.exists())
        self.assertFalse(photo.original.storage.exists(photo.original.name))
        self.confirm("identity", settings)
        self.assertFalse(BrandSettings.objects.filter(pk=settings.pk).exists())
        self.assertEqual(self.api("/api/v1/site/", locale="en", brand="automex").json()["siteName"], "Automex")
