from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from brands.models import Brand, Role
from brands.staff import save_staff
from content.catalog import ServiceKey
from content.models import Demo, MediaAsset, PageKind
from content.pages import create_page
from inquiries.delivery import alert_one, deliver_one
from inquiries.models import Inquiry, NotificationJob

from .test_brands import TOKENS
from .test_inquiries import content_tree, fixture_quote, post_quote
from .test_media import DEMO_VIDEO


@override_settings(
    FRONTEND_TOKENS=TOKENS, OPS_ALERT_URL="https://alerts.example.test/owner",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class FixtureLaunchRehearsal(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("launch-owner", "", "fixture-owner")
        cls.brands = {"automex": "en", "infinity": "ps"}
        cls.catalog = {code: content_tree(cls.owner, code, locale, service_catalog=True)
                       for code, locale in cls.brands.items()}
        staff = [
            ("publisher", Role.PUBLISHER), ("inbox", Role.INQUIRY_MANAGER),
        ]
        for name, role in staff:
            setattr(cls, name, save_staff(actor=cls.owner, account=None, assignments={("infinity", role)}, data={
                "email": f"launch-{name}@example.test", "first_name": name, "last_name": "",
                "is_active": True, "temporary_password": "launch-fixture-password",
            }))

    def publish_via_admin(self, kind, record):
        record.refresh_from_db()
        action = "workspace_editorial_action"
        submit = reverse(action, args=[kind, record.pk, "submit"])
        approve = reverse(action, args=[kind, record.pk, "approve"])
        payload = {"revision": record.latest_revision_id}
        self.assertEqual(self.client.post(submit, payload).status_code, 302)
        self.assertEqual(self.client.get(approve).status_code, 200)
        self.assertEqual(self.client.post(approve, payload).status_code, 302)
        record.refresh_from_db()
        self.assertEqual(record.live_revision_id, record.latest_revision_id)

    def demo_via_admin(self, code, locale, title, asset):
        add = reverse("workspace_add_translation", args=["demo", code, locale])
        response = self.client.post(add, {"title": title})
        self.assertEqual(response.status_code, 302)
        demo = Demo.objects.get(branch__brand_id=code, title=title)
        result = self.client.post(response["Location"], {
            "revision": demo.latest_revision_id, "title": title, "caption": title, "origin": Demo.Origin.SAMPLE,
            "asset_0": asset.pk, "asset_0_alt": "Synthetic test image" if asset.kind == MediaAsset.Kind.IMAGE else "",
        })
        self.assertEqual(result.status_code, 302)
        self.publish_via_admin("demo", demo)
        return demo

    def api_get(self, code, path, *, endpoint="page"):
        locale = self.brands[code]
        headers = {"HTTP_AUTHORIZATION": f"Bearer {TOKENS[code]}"}
        if endpoint == "media":
            return Client().get(f"/api/v1{path}", {"locale": locale}, HTTP_RANGE="bytes=0-15", **headers)
        return Client().get(f"/api/v1/{endpoint}/", {"locale": locale, "path": path}, **headers)

    def test_publication_media_revocation_pashto_quote_and_private_inbox(self):
        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        self.client.force_login(self.owner)
        entry_points = {}
        for code, locale in self.brands.items():
            brand = Brand.objects.get(pk=code)
            seo = self.catalog[code]
            marketing = seo.get_parent().specific
            add = reverse("workspace_add", args=["media", code])
            sample_image = BytesIO()
            Image.new("RGB", (12, 12), "#1e5fa8").save(sample_image, format="PNG")
            for title, name, data in [
                ("Sample report", "image.png", sample_image.getvalue()),
                ("Sample reel", "video.mp4", DEMO_VIDEO.read_bytes()),
            ]:
                response = self.client.post(add, {"title": title, "file": SimpleUploadedFile(name, data)})
                self.assertEqual(response.status_code, 302)
            image = MediaAsset.objects.get(brand=brand, title="Sample report")
            video = MediaAsset.objects.get(brand=brand, title="Sample reel")
            photo_demo = self.demo_via_admin(code, locale, "SEO report", image)
            video_demo = self.demo_via_admin(code, locale, "Video sample", video)
            video_page = create_page(
                actor=self.owner, parent=marketing, kind=PageKind.CAPABILITY, title="Video Marketing",
                slug="video-marketing", service_key=ServiceKey.DIGITAL_MARKETING,
            )
            for page, field, demo in [
                (seo, "media_demos", photo_demo), (video_page, "media_demos", video_demo),
                (marketing, "media_featuredVideo", video_demo),
            ]:
                page.refresh_from_db()
                fields = {f"position_{seo.pk}": 1, f"position_{video_page.pk}": 2} if page == marketing else {}
                editor = reverse("workspace_editor", args=["page", page.pk])
                response = self.client.post(editor, {
                    "revision": page.latest_revision_id, "title": page.title, "slug": page.slug, field: demo.pk, **fields,
                })
                self.assertEqual(response.status_code, 302)
                self.publish_via_admin("page", page)
            service = f"/{locale}/services/digital-marketing/"
            seo_url = f"{service}seo/"
            video_url = f"{service}video-marketing/"
            tiles = self.api_get(code, service).json()["page"]["content"]
            self.assertEqual(len(tiles["capabilities"]), 2)
            featured = tiles["featuredVideo"]["url"]
            seo_media = self.api_get(code, seo_url).json()["page"]["content"]["demos"][0]["media"][0]["url"]
            video_media = self.api_get(code, video_url).json()["page"]["content"]["demos"][0]["media"][0]["url"]
            for url in (featured, seo_media, video_media):
                result = self.api_get(code, url, endpoint="media")
                self.assertEqual(result.status_code, 206)
                self.assertEqual(len(b"".join(result.streaming_content)), 16)
            entry_points[code] = (seo_url, seo_media)

        pashto_seo = self.catalog["infinity"]
        quote = fixture_quote("infinity-ps-inquiry", capabilityRef=pashto_seo.capability_ref)
        self.assertEqual(post_quote(Client(), "automex", quote).status_code, 403)
        self.assertEqual(post_quote(Client(), "infinity", quote).status_code, 201)
        self.assertEqual(post_quote(Client(), "infinity", quote).status_code, 200)
        inquiry = Inquiry.objects.get()
        self.assertEqual((inquiry.brand_id, inquiry.locale, inquiry.source_path, inquiry.service_key, inquiry.capability_ref),
                         ("infinity", "ps", entry_points["infinity"][0], "digital-marketing", pashto_seo.capability_ref))
        self.assertEqual(NotificationJob.objects.count(), 1)
        self.verify_alert_delivery()

        detail = reverse("workspace_inquiry_detail", args=[inquiry.pk])
        self.client.force_login(self.publisher)
        self.assertEqual(self.client.get(detail).status_code, 403)
        remove = reverse("workspace_editorial_action", args=["page", pashto_seo.pk, "unpublish"])
        self.assertEqual(self.client.post(remove).status_code, 302)
        for code, (page, media) in entry_points.items():
            expected = (200, 206) if code == "automex" else (404, 404)
            self.assertEqual(self.api_get(code, page).status_code, expected[0])
            self.assertEqual(self.api_get(code, media, endpoint="media").status_code, expected[1])
        self.client.force_login(self.inbox)
        self.assertContains(self.client.get(detail), "Pashto")
        self.assertContains(self.client.get(detail), "No eligible notification recipients")

    def verify_alert_delivery(self):
        with self.assertLogs("inquiries.delivery", level="WARNING"):
            self.assertTrue(deliver_one())
        with patch("inquiries.delivery.requests.post", return_value=Mock(status_code=204)) as endpoint:
            self.assertTrue(alert_one())
            body = endpoint.call_args.kwargs["json"]
            self.assertEqual(body["event"], "inquiry_delivery_failed")
            self.assertEqual(body["brand"], "infinity")
