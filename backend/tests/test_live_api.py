import json
from unittest.mock import patch
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import OperationalError
from django.test import TestCase, override_settings

from brands.models import Brand
from content.catalog import ServiceKey
from content.models import BrandSettings, LocaleSettings, PageKind
from content.pages import create_page
from content.publishing import approve, save_draft, submit, unpublish

from .test_brands import TOKENS
from .test_contract import FIXTURES
from .test_publishing import publish


@override_settings(
    FRONTEND_TOKENS=TOKENS,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class LiveApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("public-owner", "", "owner-test")
        cls.trees = {}

        def page(parent, kind, *, title=None, slug=None, service="", translation=None):
            obj = create_page(actor=cls.owner, parent=parent, kind=kind,
                              title=title or kind.label, slug=slug, service_key=service, translation=translation)
            publish(obj, cls.owner)
            return obj

        for brand_code, locale in (("automex", "en"), ("infinity", "prs"), ("infinity", "en")):
            branch = Brand.objects.get(pk=brand_code).branches.get(page__locale__language_code=locale)
            original = cls.trees.get(("infinity", "prs"), {}) if brand_code == "infinity" else {}
            home = page(branch.page, PageKind.HOME, translation=original.get("home"))
            directory = page(home, PageKind.SERVICES, translation=original.get("directory"))
            market = page(directory, PageKind.SERVICE, slug="digital-marketing",
                          service=ServiceKey.DIGITAL_MARKETING, translation=original.get("market"))
            seo = page(market, PageKind.CAPABILITY, slug="seo", title=f"{brand_code} {locale} SEO",
                       service=ServiceKey.DIGITAL_MARKETING, translation=original.get("seo"))
            work = page(home, PageKind.WORK, translation=original.get("work"))
            if locale == "en":
                article = page(work, PageKind.CASE_STUDY, slug="sample-search-report")
            else:
                article = create_page(
                    actor=cls.owner, parent=work, kind=PageKind.CASE_STUDY, slug="sample-search-report",
                    title="Synthetic search report",
                )
            cls.trees[brand_code, locale] = {
                "home": home, "directory": directory, "market": market,
                "seo": seo, "work": work, "article": article, "branch": branch,
            }
        home = cls.trees["automex", "en"]["home"]
        for kind in (PageKind.ABOUT, PageKind.CONTACT, PageKind.PRIVACY):
            page(home, kind)

    def get(self, endpoint, brand="automex", locale="en", path=None):
        query = {"locale": locale}
        if path is not None:
            query["path"] = path
        return self.client.get(
            f"/api/v1/{endpoint}/", query, HTTP_AUTHORIZATION=f"Bearer {TOKENS[brand]}",
        )

    def payload(self, path, **scope):
        response = self.get("page", path=path, **scope)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()["page"]

    def test_live_endpoint_shapes_follow_the_shared_fixtures(self):
        examples = ("home", "services", "service", "capability", "work", "caseStudy", "about", "contact", "privacy")
        for example in examples:
            with self.subTest(example=example):
                wire = json.loads((FIXTURES / f"automex-en-{example}.json").read_text())
                expected = wire["response"]["body"]["page"]
                actual = self.payload(expected["path"])
                self.assertEqual(set(actual), set(expected))
                self.assertEqual(actual["type"], expected["type"])
                self.assertEqual(set(actual["content"]), set(expected["content"]))
                self.assertEqual(set(actual["seo"]), set(expected["seo"]))
        for endpoint in ("site", "sitemap"):
            fixture = json.loads((FIXTURES / f"automex-en-{endpoint}.json").read_text())
            self.assertEqual(set(self.get(endpoint).json()), set(fixture["response"]["body"]))
        market = self.payload("/en/services/digital-marketing/")["content"]
        self.assertIsNone(market["featuredVideo"])
        self.assertEqual(len(market["capabilities"]), 1)
        self.assertFalse(market["capabilities"][0]["hasDemo"])
        self.assertEqual(self.get("page", path="/en/services/missing/").json(), {"code": "not_found", "fields": {}})
        self.assertEqual(self.get("page", locale="ps", path="/ps/").status_code, 403)
        self.assertEqual(self.get("page", brand="infinity", locale="ps", path="/ps/").status_code, 404)
        self.assertEqual(self.get("page", path="//evil.example/").status_code, 400)
        with patch("api.v1.scope.Brand.objects.select_related", side_effect=OperationalError):
            self.assertEqual(self.get("site").json(), {"code": "unavailable", "fields": {}})

        tree = self.trees["automex", "en"]
        raw = f'<p onclick="bad()">Example <a linktype="page" id="{tree["seo"].pk}">SEO</a><a href="javascript:bad()">X</a></p><script>bad()</script>'
        save_draft(tree["market"], self.owner, {"body": raw})
        publish(tree["market"], self.owner)
        html = self.payload("/en/services/digital-marketing/")["content"]["bodyHtml"]
        self.assertEqual(html, '<p>Example <a href="/en/services/digital-marketing/seo/">SEO</a><a>X</a></p>')

    def test_aliases_resolve_once_and_reserve_the_old_path(self):
        auto = self.trees["automex", "en"]
        market = auto["market"]
        original = "/en/services/digital-marketing/seo/"
        final = "/en/services/search-campaigns/seo/"
        for slug in ("marketing", "search-campaigns"):
            save_draft(market, self.owner, {"slug": slug})
            publish(market, self.owner)
        for prior in (original, "/en/services/marketing/seo/"):
            redirected = self.get("page", path=prior)
            self.assertEqual(redirected.json(), {"kind": "redirect", "to": final})
            self.assertEqual(redirected["Cache-Control"], "no-store")
        self.assertEqual(self.payload(final)["title"], "automex en SEO")

        with self.assertRaisesMessage(ValidationError, "reserved"):
            create_page(
                actor=self.owner, parent=auto["directory"], kind=PageKind.SERVICE, title="Competing",
                service_key=ServiceKey.WEB, slug="digital-marketing",
            )

        save_draft(market, self.owner, {"slug": "digital-marketing"})
        publish(market, self.owner)
        self.assertEqual(self.payload(original)["path"], original)
        unpublish(market, self.owner)
        for uri in (original, final, "/en/services/marketing/seo/"):
            self.assertEqual(self.get("page", path=uri).status_code, 404)
        self.assertEqual(self.payload(original, brand="infinity")["title"], "infinity en SEO")

    def test_work_visibility_and_reviewed_home_and_navigation(self):
        tree = self.trees["infinity", "prs"]
        profile = BrandSettings.objects.create(brand_id="infinity", site_name="Infinity", live=False)
        localized = LocaleSettings.objects.create(branch=tree["branch"], live=False)
        scope = {"brand": "infinity", "locale": "prs"}
        save_draft(profile, self.owner, {"public_email": "infinity@example.test"})
        publish(profile, self.owner)
        save_draft(localized, self.owner, {"header_links": [
            {"label": "کارها", "pageId": tree["work"].pk},
        ]})
        review = submit(localized, self.owner)
        save_draft(tree["home"], self.owner, {"home_sections": {
            "hero": {"heading": "عنوان جدید"}, "featuredWork": {"heading": "کارها",
            "action": {"label": "کارها", "pageId": tree["work"].pk}},
        }})
        home_review = submit(tree["home"], self.owner)
        self.assertEqual(self.payload("/prs/", **scope)["content"]["hero"]["heading"], "")
        self.assertEqual(self.get("site", **scope).json()["headerLinks"], [])
        approve(localized, self.owner, review.revision_id)
        approve(tree["home"], self.owner, home_review.revision_id)
        self.assertEqual(self.get("site", **scope).json()["publicEmail"], "infinity@example.test")
        self.assertEqual(self.payload("/prs/", **scope)["content"]["hero"]["heading"], "عنوان جدید")
        self.assertEqual(self.get("page", path="/prs/work/", **scope).status_code, 404)
        save_draft(tree["article"], self.owner, {"slug": "نمونه"})
        publish(tree["article"], self.owner)
        self.assertEqual(self.payload(quote("/prs/work/نمونه/"), **scope)["path"], "/prs/work/نمونه/")
        self.assertEqual(len(self.payload("/prs/work/", **scope)["content"]["items"]), 1)
        self.assertEqual(self.payload("/prs/work/", **scope)["alternates"], [{"locale": "en", "path": "/en/work/"}])
        self.assertEqual(self.get("site", **scope).json()["headerLinks"], [{"label": "کارها", "path": "/prs/work/"}])
        self.assertIn("/prs/work/", {item["path"] for item in self.get("sitemap", **scope).json()["entries"]})
        self.assertEqual(len(self.payload("/prs/", **scope)["content"]["featuredWork"]["items"]), 1)

        unpublish(tree["article"], self.owner)
        self.assertEqual(self.get("page", path="/prs/work/", **scope).status_code, 404)
        self.assertNotIn("/prs/work/", {item["path"] for item in self.get("sitemap", **scope).json()["entries"]})
        self.assertEqual(self.get("site", **scope).json()["headerLinks"], [])
        self.assertEqual(self.payload("/prs/", **scope)["content"]["featuredWork"]["items"], [])
        self.assertEqual(self.payload("/en/work/", brand="infinity")["alternates"], [])
