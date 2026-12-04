from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.brands.models import Brand, Role
from apps.brands.staff import save_staff
from apps.content.catalog import ServiceKey
from apps.content.media import create_asset, page_media
from apps.content.models import BrandSettings, ContentPage, Demo, LocaleSettings, MediaAsset, PageKind, PreviewGrant
from apps.content.pages import create_page
from apps.content.publishing import save_draft, unpublish

from tests.admin.test_brands import TOKENS
from tests.content.test_publishing import publish

DEMO_VIDEO = Path(__file__).resolve().parents[1] / "fixtures" / "sample-demo.mp4"


@override_settings(
    FRONTEND_TOKENS=TOKENS,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class PrivateMediaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("media-owner", "", "test-pass")
        cls.automex = Brand.objects.get(pk="automex")
        cls.infinity = Brand.objects.get(pk="infinity")
        cls.branch = cls.infinity.branches.get(page__locale__language_code="ps")
        home = create_page(actor=cls.owner, parent=cls.branch.page, kind=PageKind.HOME, title="Infinity")
        publish(home, cls.owner)
        services = create_page(actor=cls.owner, parent=home, kind=PageKind.SERVICES, title="Services")
        publish(services, cls.owner)
        cls.marketing = create_page(
            actor=cls.owner, parent=services, kind=PageKind.SERVICE, title="Digital Marketing",
            slug="digital-marketing", service_key=ServiceKey.DIGITAL_MARKETING,
        )
        publish(cls.marketing, cls.owner)
        cls.seo, cls.video_page = [
            create_page(
                actor=cls.owner, parent=cls.marketing, kind=PageKind.CAPABILITY, title=title,
                slug=slug, service_key=ServiceKey.DIGITAL_MARKETING,
            )
            for title, slug in (("SEO", "seo"), ("Video Marketing", "video-marketing"))
        ]
        for page in (cls.seo, cls.video_page):
            publish(page, cls.owner)

    def setUp(self):
        private = self.enterContext(TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=private))
        with BytesIO() as buffer:
            Image.new("RGB", (1600, 1000), "blue").save(buffer, format="PNG")
            self.image = create_asset(
                self.owner, self.infinity, "Synthetic SEO report", SimpleUploadedFile("search.png", buffer.getvalue()),
            )
        self.video = create_asset(
            self.owner, self.infinity, "Synthetic marketing video",
            SimpleUploadedFile("showreel.mp4", DEMO_VIDEO.read_bytes()),
        )
        self.track = create_asset(
            self.owner, self.infinity, "Pashto captions",
            SimpleUploadedFile("subtitles.vtt", b"WEBVTT\n\n00:00.000 --> 00:01.000\nDemo\n"),
        )
        self.assertTrue(Path(self.image.original.path).is_relative_to(private))

    def get_asset(self, media_url, locale="ps", brand="infinity", *, width=None, **headers):
        params = {"locale": locale}
        if width is not None:
            params["width"] = width
        return self.client.get(f"/api/v1{media_url}", params,
                               HTTP_AUTHORIZATION=f"Bearer {TOKENS[brand]}", **headers)

    def demo(self, data, *, caption="Work sample", origin=Demo.Origin.SAMPLE):
        demo = Demo.objects.create(
            branch=self.branch, title="Synthetic demo", origin=origin,
            live=False,
        )
        save_draft(demo, self.owner, {"caption": caption, "media_items": data})
        return demo

    def place(self, page, slot, demos):
        save_draft(page, self.owner, {"media_slots": {slot: [demo.pk for demo in demos]}})
        publish(page, self.owner)
        page.refresh_from_db()
        return page_media(page)[0][slot][0]["media"][0]

    def test_service_cards_use_the_published_media_and_responsive_variants(self):
        demo = self.demo([{"assetId": self.image.pk, "alt": "Approved illustration"}])
        publish(demo, self.owner)
        media = self.place(self.marketing, "hero", [demo])
        self.place(self.seo, "demos", [demo])

        def content(path):
            return self.client.get("/api/v1/page/", {"locale": "ps", "path": path},
                                   HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}").json()["page"]["content"]

        directory = content("/ps/services/")["items"][0]
        self.assertEqual(directory["cardMedia"], {"heroMedia": media, "featuredVideo": None})
        self.assertEqual(content("/ps/")["services"]["items"][0]["cardMedia"], directory["cardMedia"])
        cards = content("/ps/services/digital-marketing/")["capabilities"]
        self.assertEqual(cards[0]["cardMedia"]["image"]["alt"], "Approved illustration")
        self.assertIsNone(cards[0]["cardMedia"]["video"])

        small = self.get_asset(media["url"], width=480)
        self.assertEqual(small["Content-Type"], "image/webp")
        self.assertEqual(small["Cache-Control"], "no-store")
        with Image.open(BytesIO(small.content)) as rendition:
            self.assertEqual(rendition.size, (480, 300))
        sample = self.get_asset(media["url"], width=480, HTTP_RANGE="bytes=0-31")
        self.assertEqual((sample.status_code, sample.content), (206, small.content[:32]))
        self.assertEqual(self.get_asset(media["url"], "en", "automex", width=480).status_code, 404)

        unpublish(demo, self.owner)
        self.assertIsNone(content("/ps/services/")["items"][0]["cardMedia"]["heroMedia"])
        self.assertEqual(self.get_asset(media["url"], width=480).status_code, 404)

    def test_editor_upload_dialog_reuses_scoped_asset_validation(self):
        editor = save_staff(actor=self.owner, account=None, assignments={("infinity", Role.EDITOR)}, data={
            "email": "dialog-editor@example.test", "first_name": "Media", "last_name": "Editor",
            "is_active": True, "temporary_password": "dialog-editor-fixture-password",
        })
        self.client.force_login(editor)

        def upload(brand, kinds):
            return self.client.post(reverse("workspace_upload_asset", args=[brand]), {
                "title": "Dialog video", "kinds": kinds,
                "file": SimpleUploadedFile("dialog.mp4", DEMO_VIDEO.read_bytes()),
            })

        self.assertEqual(upload("automex", "video").status_code, 403)
        self.assertEqual(upload("infinity", "image").status_code, 400)
        self.assertFalse(MediaAsset.objects.filter(title="Dialog video").exists())
        response = upload("infinity", "video")
        self.assertEqual(response.status_code, 201)
        asset = MediaAsset.objects.get(pk=response.json()["id"])
        self.assertEqual((asset.brand_id, asset.kind), ("infinity", MediaAsset.Kind.VIDEO))
        self.assertEqual(response.json()["preview"], reverse("workspace_asset", args=[asset.pk]))

    def test_edit_media_title_is_scoped_and_preserves_the_published_photo(self):
        editor = save_staff(actor=self.owner, account=None, assignments={("infinity", Role.EDITOR)}, data={
            "email": "image-editor@example.test", "first_name": "Image", "last_name": "Editor",
            "is_active": True, "temporary_password": "media-editor-fixture-password",
        })
        other = create_asset(self.owner, self.automex, "Automex image",
                             SimpleUploadedFile("other.png", Path(self.image.original.path).read_bytes()))
        demo = self.demo([{"assetId": self.image.pk, "alt": "Search report"}])
        publish(demo, self.owner)
        published = self.place(self.seo, "demos", [demo])
        file_names = (self.image.original.name, self.image.rendition.name)

        client = Client(enforce_csrf_checks=True)
        client.force_login(editor)
        edit = reverse("workspace_edit_asset", args=[self.image.pk])
        foreign_edit = reverse("workspace_edit_asset", args=[other.pk])
        library = reverse("workspace_records", args=["media"], query={"brand": "infinity"})
        response = client.get(library)
        self.assertContains(response, edit)
        self.assertNotContains(response, foreign_edit)
        self.assertContains(client.get(edit), 'value="Synthetic SEO report"')
        self.assertEqual(client.get(foreign_edit).status_code, 403)
        self.assertEqual(client.post(edit, {"title": "Invalid request"}).status_code, 403)
        csrf = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        self.assertEqual(client.post(foreign_edit, {**csrf, "title": "Foreign title"}).status_code, 403)
        for title in (" ", "x" * 181):
            self.assertIn("title", client.post(edit, {**csrf, "title": title}).context["form"].errors)
        self.assertRedirects(client.post(edit, {**csrf, "title": "  Updated SEO image  "}), library)
        self.assertContains(client.get(library), "Updated SEO image")
        self.image.refresh_from_db()
        self.assertEqual(self.image.title, "Updated SEO image")
        self.assertEqual((self.image.original.name, self.image.rendition.name), file_names)
        self.assertEqual(page_media(self.seo)[0]["demos"][0]["media"][0], published)
        self.assertEqual(self.get_asset(published["url"]).status_code, 200)

    def test_media_library_previews_caption_usage_and_preserves_filters(self):
        demo = self.demo([{"assetId": self.video.pk, "posterId": self.image.pk, "speech": True,
                           "tracks": [{"assetId": self.track.pk, "locale": "ps", "label": "Pashto"}]}])
        filters = {"brand": "infinity", "kind": "captions", "q": "Pashto", "sort": "title", "page": "1"}
        listing = reverse("workspace_records", args=["media"], query=filters)
        edit = reverse("workspace_edit_asset", args=[self.track.pk], query={**filters, "source": "media"})
        delete = reverse("workspace_editorial_delete", args=["media", self.track.pk], query={**filters, "source": "media"})
        details = reverse("workspace_records", args=["media"], query={**filters, "asset": self.track.pk})
        self.client.force_login(self.owner)
        preview = self.client.get(details)
        self.assertContains(preview, "WEBVTT")
        self.assertContains(preview, "Synthetic demo")
        self.assertContains(preview, reverse("workspace_editor", args=["demo", demo.pk]))
        confirmation = self.client.get(delete)
        self.assertContains(confirmation, "Synthetic demo")
        self.assertEqual(confirmation.context["back"], listing)
        self.assertRedirects(self.client.post(edit, {"title": "Pashto caption track"}), listing)

        self.image.rendition.storage.delete(self.image.rendition.name)
        image = reverse("workspace_asset", args=[self.image.pk])
        response = self.client.head(image)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.image.original.storage.delete(self.image.original.name)
        details = reverse("workspace_records", args=["media"], query={"brand": "infinity", "asset": self.image.pk})
        self.assertContains(self.client.get(details), "File unavailable")
        self.assertEqual(self.client.get(image).status_code, 404)

    def test_uploaded_videos_in_both_service_hero_fields_require_locale_review(self):
        image_demo = self.demo([{"assetId": self.image.pk, "alt": "Search report"}])
        publish(image_demo, self.owner)
        live_hero = self.place(self.marketing, "hero", [image_demo])
        other_video = create_asset(
            self.owner, self.automex, "Other brand video",
            SimpleUploadedFile("other.mp4", DEMO_VIDEO.read_bytes()),
        )
        self.client.force_login(self.owner)
        editor = reverse("workspace_editor", args=["page", self.marketing.pk])
        response = self.client.get(editor)
        self.assertContains(response, f'value="video:{self.video.pk}"', count=2)
        self.assertNotContains(response, f'value="video:{other_video.pk}"')
        self.assertContains(response, reverse("workspace_asset", args=[self.video.pk]))
        self.assertContains(response, 'data-kind="video"')
        fields = response.context["form"].fields
        for field in ("media_hero", "media_featuredVideo"):
            self.assertIn("Uploaded videos", dict(fields[field].choices))
        self.assertIn("Uploaded images", dict(fields["media_hero"].choices))
        self.assertNotIn("Uploaded images", dict(fields["media_featuredVideo"].choices))

        form = {
            "revision": self.marketing.latest_revision_id, "title": self.marketing.title, "slug": self.marketing.slug,
            f"position_{self.seo.pk}": 1, f"position_{self.video_page.pk}": 2,
        }
        self.assertContains(self.client.post(editor, {**form, "media_featuredVideo": f"video:{other_video.pk}"}),
                            "Select a valid choice.")
        self.assertEqual(Demo.objects.count(), 1)
        data = {**form, "media_hero": f"video:{self.video.pk}", "media_featuredVideo": f"video:{self.video.pk}"}
        saved = self.client.post(editor, data, follow=True)
        self.assertRedirects(saved, editor)
        self.assertContains(self.client.post(editor, data), "This draft has changed.")
        self.assertEqual(Demo.objects.count(), 2)

        self.marketing.refresh_from_db()
        self.assertEqual(page_media(self.marketing)[0]["hero"][0]["media"], [live_hero])
        draft = self.marketing.get_latest_revision_as_object()
        demo = Demo.objects.get(pk=draft.media_slots["hero"][0])
        self.assertEqual(draft.media_slots["featuredVideo"], [demo.pk])
        self.assertContains(saved, f'href="{reverse("workspace_editor", args=["demo", demo.pk])}"')
        self.assertFalse(demo.live)
        self.assertEqual(demo.branch_id, self.branch.pk)
        self.assertEqual(demo.get_latest_revision_as_object().media_items, [{"assetId": self.video.pk}])
        with self.assertRaisesMessage(ValidationError, "Publish this demo before using it on a live page."):
            publish(self.marketing, self.owner)
        save_draft(demo, self.owner, {"caption": "Reviewed video"})
        publish(demo, self.owner)
        save_draft(self.marketing, self.owner, {"media_slots": {"featuredVideo": [demo.pk]}})
        publish(self.marketing, self.owner)
        response = self.client.get("/api/v1/page/", {"locale": "ps", "path": "/ps/services/digital-marketing/"},
                                   HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
        self.assertEqual(response.status_code, 200)
        content = response.json()["page"]["content"]
        hero = content["heroMedia"]
        self.assertEqual(hero, content["featuredVideo"])
        self.assertEqual(hero["kind"], "video")
        self.assertEqual(self.get_asset(hero["url"], HTTP_RANGE="bytes=0-31").status_code, 206)

    def test_home_hero_library_image_is_scoped_and_saved_to_a_draft_demo(self):
        home = ContentPage.objects.get(brand=self.infinity, kind=PageKind.HOME)
        editor = reverse("workspace_editor", args=["page", home.pk])
        self.client.force_login(self.owner)
        data = {"title": home.title, "revision": home.latest_revision_id}
        with self.image.original.open("rb") as original:
            other = create_asset(self.owner, self.automex, "Other brand", SimpleUploadedFile("other.png", original.read()))
        for invalid in (f"image:{other.pk}", f"image:{self.track.pk}"):
            response = self.client.post(editor, {**data, "media_hero": invalid})
            self.assertIn("media_hero", response.context["form"].errors)
        response = self.client.post(editor, {**data, "media_hero": f"image:{self.image.pk}"})
        self.assertEqual(response.status_code, 302)
        home.refresh_from_db()
        demo = Demo.objects.get(pk=home.get_latest_revision_as_object().media_slots["hero"][0])
        self.assertFalse(demo.live)
        self.assertEqual(demo.branch, self.branch)
        self.assertEqual(demo.get_latest_revision_as_object().media_items, [{"assetId": self.image.pk}])
        self.assertNotIn("hero", home.media_slots)

    def test_uploaded_home_hero_video_stays_draft_until_reviewed(self):
        home = ContentPage.objects.get(brand=self.infinity, kind=PageKind.HOME)
        editor = reverse("workspace_editor", args=["page", home.pk])
        self.client.force_login(self.owner)

        def public_hero():
            response = self.client.get("/api/v1/page/", {"locale": "ps", "path": "/ps/"},
                                       HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
            return response.json()["page"]["content"]["hero"]["media"]

        self.assertIsNone(public_hero())
        data = {"revision": home.latest_revision_id, "title": home.title, "media_hero": f"video:{self.video.pk}"}
        self.assertContains(self.client.post(editor, {**data, "intent": "publish"}), "Save the page as a draft first")
        self.assertEqual(self.client.post(editor, data).status_code, 302)
        self.assertIsNone(public_hero())
        home.refresh_from_db()
        demo = Demo.objects.get(pk=home.get_latest_revision_as_object().media_slots["hero"][0])
        self.assertEqual(demo.branch, self.branch)
        save_draft(demo, self.owner, {"caption": "Reviewed hero", "media_items": [{
            "assetId": self.video.pk, "posterId": self.image.pk, "speech": True,
            "tracks": [{"assetId": self.track.pk, "locale": "ps", "label": "Pashto"}],
        }]})
        publish(demo, self.owner)
        self.assertEqual(self.client.post(editor, {
            **data, "revision": home.latest_revision_id, "media_hero": demo.pk, "intent": "publish",
        }).status_code, 302)
        media = public_hero()
        self.assertEqual(media["kind"], "video")
        self.assertIsNotNone(media["posterUrl"])
        self.assertEqual(media["tracks"][0]["locale"], "ps")
        self.assertEqual(self.get_asset(media["url"], HTTP_RANGE="bytes=0-31").status_code, 206)

    def test_case_study_gallery_includes_the_published_cover_and_video(self):
        home = self.marketing.get_parent().get_parent().specific
        work = create_page(actor=self.owner, parent=home, kind=PageKind.WORK, title="Work", slug="work")
        publish(work, self.owner)
        study = create_page(actor=self.owner, parent=work, kind=PageKind.CASE_STUDY,
                            title="Search report", slug="search-report")
        cover = self.demo([{"assetId": self.image.pk, "alt": "Search report cover"}])
        video = self.demo([{
            "assetId": self.video.pk,
            "posterId": self.image.pk,
            "tracks": [{"assetId": self.track.pk, "locale": "ps", "label": "Pashto"}],
        }])
        for demo in (cover, video):
            publish(demo, self.owner)
        save_draft(study, self.owner, {"media_slots": {"cover": [cover.pk], "media": [video.pk]}})
        publish(study, self.owner)

        def page_content(path):
            response = self.client.get("/api/v1/page/", {"locale": "ps", "path": path},
                                       HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
            self.assertEqual(response.status_code, 200)
            return response.json()["page"]["content"]

        study_path = "/ps/work/search-report/"
        image, clip = page_content(study_path)["media"]
        self.assertEqual(image, page_content("/ps/work/")["items"][0]["cover"])
        self.assertEqual(image["kind"], "image")
        self.assertEqual(image["alt"], "Search report cover")
        self.assertEqual(self.get_asset(image["url"])["Content-Type"], "image/webp")
        self.assertEqual(clip["kind"], "video")
        self.assertEqual(self.get_asset(clip["url"], HTTP_RANGE="bytes=0-31").status_code, 206)
        self.assertEqual(self.get_asset(clip["posterUrl"]).status_code, 200)
        self.assertEqual(self.get_asset(clip["tracks"][0]["url"]).status_code, 200)

        unpublish(cover, self.owner)
        self.assertEqual(page_content(study_path)["media"], [clip])
        self.assertEqual(self.get_asset(image["url"]).status_code, 404)

    def test_work_cards_require_two_distinct_published_gallery_images(self):
        home = self.marketing.get_parent().get_parent().specific
        work = create_page(actor=self.owner, parent=home, kind=PageKind.WORK, title="Work", slug="work")
        publish(work, self.owner)
        study = create_page(actor=self.owner, parent=work, kind=PageKind.CASE_STUDY,
                            title="IntelliCart", slug="intellicart")
        images = []
        for color in ("green", "red"):
            with BytesIO() as buffer:
                Image.new("RGB", (80, 60), color).save(buffer, format="PNG")
                images.append(create_asset(self.owner, self.infinity, color,
                                           SimpleUploadedFile(f"{color}.png", buffer.getvalue())))
        cover = self.demo([{"assetId": self.image.pk, "alt": "Cover"}])
        first = self.demo([
            {"assetId": self.image.pk, "alt": "Repeated cover"},
            {"assetId": images[0].pk, "alt": "First supporting image"},
            {"assetId": self.video.pk, "posterId": self.image.pk},
        ])
        duplicate = self.demo([{"assetId": images[0].pk, "alt": "Repeated gallery image"}])
        second = self.demo([{"assetId": images[1].pk, "alt": "Second supporting image"}])
        for demo in (cover, first, duplicate, second):
            publish(demo, self.owner)

        def card_images():
            for path in ("/ps/", "/ps/work/"):
                response = self.client.get("/api/v1/page/", {"locale": "ps", "path": path},
                                           HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
                self.assertEqual(response.status_code, 200)
                content = response.json()["page"]["content"]
                items = content["featuredWork"]["items"] if path == "/ps/" else content["items"]
                yield items[0]["supportingImages"]

        save_draft(study, self.owner, {
            "media_slots": {"cover": [cover.pk], "media": [first.pk, duplicate.pk]},
        })
        publish(study, self.owner)
        self.assertEqual(list(card_images()), [[], []])
        save_draft(study, self.owner, {
            "media_slots": {"cover": [cover.pk], "media": [first.pk, duplicate.pk, second.pk]},
        })
        self.assertEqual(list(card_images()), [[], []])
        publish(study, self.owner)
        home_images, work_images = card_images()
        self.assertEqual(home_images, work_images)
        self.assertEqual([image["alt"] for image in work_images], ["First supporting image", "Second supporting image"])
        for image in work_images:
            self.assertEqual(self.get_asset(image["url"]).status_code, 200)
            self.assertEqual(self.get_asset(image["url"], locale="en").status_code, 404)
        unpublish(second, self.owner)
        self.assertEqual(list(card_images()), [[], []])

    def test_service_redesign_media_through_workspace_and_public_api(self):
        image_demo = self.demo([{"assetId": self.image.pk, "alt": "Search report"}], caption="Image example")
        video_demo = self.demo([
            {"assetId": self.video.pk, "posterId": self.image.pk},
            {"assetId": self.image.pk, "alt": "Supporting report"},
        ], caption="Video example")
        for demo in (image_demo, video_demo):
            publish(demo, self.owner)
        legacy = self.place(self.marketing, "featuredVideo", [video_demo])
        gallery = self.place(self.seo, "demos", [image_demo])

        service_path = "/ps/services/digital-marketing/"
        capability_path = f"{service_path}seo/"

        def content(path):
            response = self.client.get("/api/v1/page/", {"locale": "ps", "path": path},
                                       HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
            self.assertEqual(response.status_code, 200)
            return response.json()["page"]["content"]

        self.assertEqual(content(service_path)["heroMedia"], legacy)
        self.assertEqual(content(capability_path)["heroMedia"], gallery)
        self.assertEqual(content(service_path)["capabilities"][0]["previewMedia"], gallery)
        self.assertIsNone(content(service_path)["capabilities"][1]["previewMedia"])

        self.client.force_login(self.owner)
        editor = reverse("workspace_editor", args=["page", self.marketing.pk])
        self.assertContains(self.client.get(editor), "Hero media")
        self.assertEqual(self.client.post(editor, {
            "revision": self.marketing.latest_revision_id, "title": self.marketing.title,
            "slug": self.marketing.slug, "media_hero": image_demo.pk, "media_featuredVideo": video_demo.pk,
            f"position_{self.seo.pk}": 1, f"position_{self.video_page.pk}": 2,
        }).status_code, 302)
        self.assertEqual(content(service_path)["heroMedia"], legacy)
        publish(self.marketing, self.owner)
        service = content(service_path)
        self.assertEqual(service["heroMedia"]["kind"], "image")
        self.assertEqual(service["featuredVideo"], legacy)

        editor = reverse("workspace_editor", args=["page", self.seo.pk])
        self.assertContains(self.client.get(editor), "Media on the parent service")
        self.assertEqual(self.client.post(editor, {
            "revision": self.seo.latest_revision_id, "title": self.seo.title, "slug": self.seo.slug,
            "media_hero": video_demo.pk, "media_servicePreview": video_demo.pk, "media_demos": [image_demo.pk],
        }).status_code, 302)
        save_draft(self.seo, self.owner, {"body": '<p onclick="bad()">Published section</p><script>bad()</script>'})
        self.assertEqual(content(service_path)["capabilities"][0]["bodyHtml"], "")
        self.assertEqual(content(capability_path)["heroMedia"], gallery)
        publish(self.seo, self.owner)

        section = content(service_path)["capabilities"][0]
        detail = content(capability_path)
        self.assertEqual(section["bodyHtml"], "<p>Published section</p>")
        self.assertEqual(section["bodyHtml"], detail["bodyHtml"])
        self.assertTrue(section["hasDemo"])
        hero = detail["heroMedia"]
        inline = section["previewMedia"]
        self.assertEqual((hero["kind"], inline["kind"]), ("video", "video"))
        self.assertNotEqual(hero["url"], inline["url"])
        self.assertEqual(detail["demos"][0]["media"], [gallery])
        self.seo.refresh_from_db()
        slots, _ = page_media(self.seo)
        self.assertEqual(len(slots["hero"][0]["media"]), 1)
        self.assertEqual(len(slots["servicePreview"][0]["media"]), 1)
        self.assertEqual(self.get_asset(inline["url"], HTTP_RANGE="bytes=0-31").status_code, 206)
        self.assertEqual(self.get_asset(inline["posterUrl"]).status_code, 200)
        self.assertEqual(self.get_asset(inline["url"], locale="prs").status_code, 404)
        self.assertEqual(self.get_asset(inline["url"], locale="en", brand="automex").status_code, 404)

        save_draft(self.seo, self.owner, {"media_slots": {"hero": [video_demo.pk], "demos": [image_demo.pk]}})
        self.assertEqual(self.get_asset(inline["url"]).status_code, 200)
        publish(self.seo, self.owner)
        self.assertEqual(self.get_asset(inline["url"]).status_code, 404)
        self.assertEqual(self.get_asset(hero["url"]).status_code, 200)
        self.assertEqual(content(service_path)["capabilities"][0]["previewMedia"], gallery)
        unpublish(self.seo, self.owner)
        self.assertEqual([item["title"] for item in content(service_path)["capabilities"]], ["Video Marketing"])
        self.assertEqual(self.get_asset(hero["url"]).status_code, 404)

    def test_rendition_range_and_independent_placement_revocation(self):
        seo_demo = self.demo([{"assetId": self.image.pk, "alt": "Synthetic search report chart"}])
        video_demo = self.demo([{
            "assetId": self.video.pk, "posterId": self.image.pk, "speech": True,
            "tracks": [{"assetId": self.track.pk, "locale": "ps", "label": "پښتو"}],
        }])
        for demo in (seo_demo, video_demo):
            publish(demo, self.owner)
        image = self.place(self.seo, "demos", [seo_demo])
        video = self.place(self.marketing, "featuredVideo", [video_demo])
        other_placement = self.place(self.video_page, "demos", [video_demo])

        result = self.get_asset(image["url"])
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result["Content-Type"], "image/webp")
        with Image.open(BytesIO(b"".join(result.streaming_content))) as actual:
            self.assertEqual(actual.width, 1280)
        self.assertIn("بېلګه", image["caption"])
        self.assertNotIn(self.image.rendition.name, image["url"])

        ranged = self.get_asset(video["url"], HTTP_RANGE="bytes=32-63")
        self.assertEqual(ranged.status_code, 206)
        self.assertEqual(ranged["Cache-Control"], "no-store")
        self.assertEqual(ranged["Content-Range"], f"bytes 32-63/{DEMO_VIDEO.stat().st_size}")
        self.assertEqual(b"".join(ranged.streaming_content), DEMO_VIDEO.read_bytes()[32:64])
        invalid = self.get_asset(video["url"], HTTP_RANGE="bytes=99999-")
        self.assertEqual(invalid.status_code, 416)
        self.assertEqual(self.get_asset(video["posterUrl"]).status_code, 200)
        self.assertEqual(self.get_asset(video["tracks"][0]["url"]).status_code, 200)
        self.assertNotEqual(video["url"], other_placement["url"])

        save_draft(self.marketing, self.owner, {"media_slots": {}})
        self.assertEqual(self.get_asset(video["url"]).status_code, 200)
        publish(self.marketing, self.owner)
        for revoked in [video["url"], video["posterUrl"], video["tracks"][0]["url"]]:
            self.assertEqual(self.get_asset(revoked).status_code, 404)
        self.assertEqual(self.get_asset(other_placement["url"]).status_code, 200)
        unpublish(self.marketing, self.owner)
        self.assertEqual(self.get_asset(other_placement["url"]).status_code, 404)

    def test_draft_cross_brand_wrong_locale_and_proxy_handoff(self):
        demo = self.demo([{"assetId": self.image.pk, "alt": "Synthetic search report chart"}])
        save_draft(self.seo, self.owner, {"media_slots": {"demos": [demo.pk]}})
        page = ContentPage.objects.get(pk=self.seo.pk).get_latest_revision_as_object()
        demo.refresh_from_db()
        staged = page_media(page, demo_overrides={demo.pk: demo.get_latest_revision_as_object()})[0]
        hypothetical = staged["demos"][0]["media"][0]["url"]
        self.assertEqual(self.get_asset(hypothetical).status_code, 404)
        with self.assertRaises(ValidationError):
            publish(self.seo, self.owner)

        publish(demo, self.owner)
        publish(self.seo, self.owner)
        self.assertEqual(self.get_asset(hypothetical, locale="prs").status_code, 404)
        self.assertEqual(self.get_asset(hypothetical, locale="en", brand="automex").status_code, 404)
        raw = self.client.get(f"/_private_media/{self.image.rendition.name}")
        self.assertEqual(raw.status_code, 404)
        with override_settings(PRIVATE_MEDIA_ACCEL_PREFIX="/_private_media/"):
            result = self.get_asset(hypothetical, HTTP_RANGE="bytes=0-32")
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result["Content-Type"], "image/webp")
            self.assertEqual(result["X-Accel-Redirect"], f"/_private_media/{self.image.rendition.name}")
            self.assertEqual(result.content, b"")

    def test_publication_rejects_missing_accessibility_and_client_approval(self):
        cases = [
            (self.demo([{"assetId": self.image.pk}]), "alternative text"),
            (self.demo([{"assetId": self.video.pk, "speech": True}]), "caption track"),
            (self.demo([{"assetId": self.image.pk, "alt": "Sample"}], origin=Demo.Origin.CLIENT), "publication permission"),
        ]
        for demo, error in cases:
            with self.subTest(issue=error):
                with self.assertRaisesMessage(ValidationError, error):
                    publish(demo, self.owner)
                self.assertFalse(Demo.objects.get(pk=demo.pk).live)

        profile = BrandSettings.objects.create(brand=self.automex, site_name="Automex", live=False)
        with self.assertRaises(ValidationError):
            save_draft(profile, self.owner, {"logo_asset_id": self.image.pk})
        with self.assertRaises(PermissionDenied):
            create_asset(get_user_model().objects.create_user("unassigned"), self.infinity, "Denied",
                         SimpleUploadedFile("search.png", b"unused"))

    @override_settings(FRONTEND_PREVIEW_ORIGINS={
        "infinity": "https://infinity.stage.example.test", "automex": "https://automex.stage.example.test",
    })
    def test_scoped_draft_preview_handoff_and_expiration(self):
        editor = save_staff(actor=self.owner, account=None, assignments={("infinity", Role.EDITOR)}, data={
            "email": "preview-editor@example.test", "first_name": "Preview",
            "last_name": "Editor", "is_active": True, "temporary_password": "test-preview-password",
        })
        self.client.force_login(editor)
        sample = self.demo([{"assetId": self.image.pk, "alt": "Draft sample"}])
        changes = {"title": "Draft SEO", "media_slots": {"demos": [sample.pk]}}
        review = save_draft(self.seo, editor, changes)
        issued = self.client.post(reverse("workspace_preview", args=[review.pk]), {"locale": "ps"})
        self.assertEqual(issued.status_code, 200)
        self.assertIn("no-store", issued["Cache-Control"])
        url = urlsplit(issued.context["preview_url"])
        self.assertEqual(url.netloc, "infinity.stage.example.test")
        grant = parse_qs(url.query)["grant"][0]

        def preview(token=grant, locale="ps", brand="infinity"):
            return self.client.post("/api/v1/preview/", {"locale": locale, "grant": token},
                                    content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {TOKENS[brand]}")

        response = preview()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(response.json()["page"]["title"], "Draft SEO")
        self.assertEqual(response.json()["site"]["direction"], "rtl")
        photo_url = response.json()["page"]["content"]["demos"][0]["media"][0]["url"]
        self.assertNotIn(grant, photo_url)
        self.assertEqual(self.get_asset(photo_url).status_code, 404)
        authorized = self.get_asset(photo_url, HTTP_X_PREVIEW_GRANT=grant)
        self.assertEqual(authorized.status_code, 200)
        self.assertEqual(authorized["Cache-Control"], "no-store")
        self.assertEqual(preview(locale="prs").status_code, 403)
        self.assertEqual(preview(locale="en", brand="automex").status_code, 403)
        actual = self.client.get("/api/v1/page/", {"locale": "ps", "path": "/ps/services/digital-marketing/seo/"},
                                 HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
        self.assertEqual(actual.json()["page"]["title"], "SEO")
        self.assertEqual(actual.json()["page"]["content"]["demos"], [])

        new = save_draft(self.seo, editor, {"title": "Newer SEO draft"})
        self.assertNotEqual(review.pk, new.pk)
        self.assertEqual(preview().json()["page"]["title"], "Draft SEO")
        other = save_draft(self.video_page, editor, {"media_slots": {"demos": [sample.pk]}})
        other_link = self.client.post(reverse("workspace_preview", args=[other.pk])).context["preview_url"]
        other_grant = parse_qs(urlsplit(other_link).query)["grant"][0]
        self.assertEqual(self.get_asset(photo_url, HTTP_X_PREVIEW_GRANT=other_grant).status_code, 404)

        profile = LocaleSettings.objects.create(branch=self.branch, live=False)
        settings_revision = save_draft(profile, editor, {"seo_title": "Draft Pashto title"})
        settings_preview = self.client.post(reverse("workspace_preview", args=[settings_revision.pk]))
        settings_grant = parse_qs(urlsplit(settings_preview.context["preview_url"]).query)["grant"][0]
        self.assertEqual(preview(token=settings_grant).json()["site"]["seoDefaults"]["title"], "Draft Pashto title")
        site = self.client.get("/api/v1/site/", {"locale": "ps"},
                               HTTP_AUTHORIZATION=f"Bearer {TOKENS['infinity']}")
        self.assertIsNone(site.json()["seoDefaults"]["title"])

        PreviewGrant.objects.update(expires_at=timezone.now())
        self.assertEqual(preview().status_code, 403)
        self.assertEqual(self.get_asset(photo_url, HTTP_X_PREVIEW_GRANT=grant).status_code, 403)

    def test_preview_origins_follow_the_brand_and_fail_closed_when_unconfigured(self):
        home = create_page(actor=self.owner, parent=self.automex.branches.get().page, kind=PageKind.HOME, title="Automex")
        self.client.force_login(self.owner)
        with override_settings(FRONTEND_PREVIEW_ORIGINS={"automex": "http://127.0.0.1:4321"}):
            issued = self.client.post(reverse("workspace_preview", args=[home.latest_revision_id]))
            self.assertEqual(issued.status_code, 200)
            url = urlsplit(issued.context["preview_url"])
            self.assertEqual((url.scheme, url.netloc, url.path), ("http", "127.0.0.1:4321", "/preview/"))
            self.assertEqual(parse_qs(url.query)["locale"], ["en"])
            before = PreviewGrant.objects.count()
            missing = self.client.post(reverse("workspace_preview", args=[self.seo.latest_revision_id]))
            self.assertContains(missing, "The preview frontend for Infinity", status_code=503)
            self.assertEqual(PreviewGrant.objects.count(), before)
