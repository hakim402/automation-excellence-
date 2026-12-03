import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from django.test import SimpleTestCase

FIXTURES = Path(__file__).resolve().parents[3] / "frontends" / "packages" / "api-contract" / "fixtures"
ERRORS = {
    400: "invalid_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    409: "submission_conflict",
    422: "validation_failed",
    429: "rate_limited",
    503: "unavailable",
}
BRAND_LOCALES = {"automex": {"en"}, "infinity": {"prs", "ps", "en"}}


class ContractFixturesTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cases = {path.stem: json.loads(path.read_text()) for path in FIXTURES.glob("*.json")}

    def test_page_settings_and_sitemap_examples(self):
        settings = defaultdict(set)
        pages = set()
        sitemaps = defaultdict(set)
        for name, case in self.cases.items():
            self.assertEqual(case["name"], name)
            brand = case["brand"]
            result = case["response"]
            if result["status"] != 200 or "body" not in result:
                continue
            url = urlsplit(case["request"]["path"])
            locale = parse_qs(url.query).get("locale", [None])[0]
            payload = result["body"]
            with self.subTest(name=name):
                if url.path == "/api/v1/site/":
                    settings[brand].add(locale)
                    self.assertEqual(payload["locale"], locale)
                    self.assertEqual(payload["direction"], "ltr" if locale == "en" else "rtl")
                    self.assertEqual(set(payload["seoDefaults"]), {"title", "description"})
                    for link in payload["headerLinks"] + payload["footerLinks"]:
                        self.assertTrue(link["path"].startswith(f"/{locale}/"))
                elif url.path == "/api/v1/page/" and payload["kind"] == "page":
                    page = payload["page"]
                    pages.add(page["type"])
                    self.assertEqual(page["path"], parse_qs(url.query)["path"][0])
                    self.assertEqual(page["locale"], locale)
                    self.assertEqual(set(page["seo"]), {"title", "description"})
                    self.assert_alternates(page["alternates"], brand, locale)
                elif url.path == "/api/v1/page/":
                    self.assertEqual(payload["kind"], "redirect")
                    self.assertTrue(payload["to"].startswith(f"/{locale}/"))
                    self.assertEqual(result["headers"]["Cache-Control"], "no-store")
                elif url.path == "/api/v1/sitemap/":
                    sitemaps[brand].add(locale)
                    for entry in payload["entries"]:
                        self.assertTrue(entry["path"].startswith(f"/{locale}/"))
                        self.assert_alternates(entry["alternates"], brand, locale)

        self.assertEqual(pages, {"home", "services", "service", "capability", "work", "caseStudy", "about", "contact", "privacy"})
        self.assertEqual(settings, BRAND_LOCALES)
        self.assertEqual(sitemaps, BRAND_LOCALES)

    def assert_alternates(self, alternates, brand, locale):
        for alternate in alternates:
            target = alternate["locale"]
            self.assertIn(target, BRAND_LOCALES[brand] - {locale})
            self.assertTrue(alternate["path"].startswith(f"/{target}/"))
            self.assertTrue(alternate["path"].endswith("/"))

    def test_error_envelopes_and_retry_examples(self):
        statuses = set()
        for case in self.cases.values():
            response = case["response"]
            status = response["status"]
            if status in ERRORS:
                with self.subTest(case=case["name"]):
                    statuses.add(status)
                    self.assertEqual(set(response["body"]), {"code", "fields"})
                    self.assertEqual(response["body"]["code"], ERRORS[status])
                    self.assertIsInstance(response["body"]["fields"], dict)
        self.assertEqual(statuses, set(ERRORS))

        accepted = self.cases["infinity-ps-inquiry"]
        retried = self.cases["infinity-ps-identical-retry"]
        self.assertEqual(accepted["request"], retried["request"])
        self.assertEqual(accepted["response"], {"status": 201, "body": {"status": "received"}})
        self.assertEqual(retried["response"], {"status": 200, "body": {"status": "received"}})
        self.assertIn("Retry-After", self.cases["infinity-ps-inquiry-throttle"]["response"]["headers"])
        self.assertIn("countryCode", self.cases["automex-en-inquiry"]["request"]["body"]["location"])
        self.assertIn("city", accepted["request"]["body"]["location"])

    def test_preview_and_delivery_examples(self):
        preview = self.cases["infinity-ps-preview"]
        live = self.cases["infinity-ps-capability"]["response"]["body"]["page"]
        draft = preview["response"]["body"]["page"]
        self.assertEqual(draft["path"], live["path"])
        self.assertNotEqual(draft["title"], live["title"])
        self.assertEqual(preview["response"]["headers"]["Cache-Control"], "no-store")
        draft_media = self.cases["infinity-ps-draft-media"]
        grant = preview["request"]["body"]["grant"]
        self.assertEqual(draft_media["request"]["headers"]["X-Preview-Grant"], grant)
        self.assertEqual(draft_media["response"]["headers"]["Cache-Control"], "no-store")
        partial = self.cases["automex-video-range"]["response"]
        self.assertEqual(partial["status"], 206)
        self.assertEqual(partial["headers"]["Content-Range"], "bytes 0-1023/4096")
