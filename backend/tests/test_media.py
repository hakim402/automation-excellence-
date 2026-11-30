from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from brands.models import Brand, Role
from brands.staff import save_staff
from content.catalog import ServiceKey
from content.media import create_asset, page_media
from content.models import BrandSettings, ContentPage, Demo, LocaleSettings, PageKind, PreviewGrant
from content.pages import create_page
from content.publishing import approve, save_draft, submit, unpublish

from .test_brands import TOKENS
from .test_publishing import publish

DEMO_VIDEO = Path(__file__).parent / "fixtures" / "sample-demo.mp4"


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

    def get_asset(self, media_url, locale="ps", brand="infinity", **headers):
        return self.client.get(f"/api/v1{media_url}", {"locale": locale},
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
        pending = self.seo.revisions.order_by("-pk").first()
        approve(self.seo, self.owner, pending.pk)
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
                submit(demo, self.owner)
                demo.refresh_from_db()
                with self.assertRaisesMessage(ValidationError, error):
                    approve(demo, self.owner, demo.latest_revision_id)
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
        submit(self.seo, editor)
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
