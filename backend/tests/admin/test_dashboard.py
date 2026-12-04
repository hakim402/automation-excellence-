from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.brands.models import Brand, Role
from apps.brands.staff import save_staff
from apps.content.models import Demo, LocaleSettings, PageKind
from apps.content.pages import create_page
from apps.content.publishing import save_draft, unpublish
from apps.inquiries.models import Inquiry, NotificationJob

from tests.inquiries.test_inquiry_workflow import saved_inquiry
from tests.content.test_publishing import publish


MONDAY = datetime(2026, 11, 30, tzinfo=UTC)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("reports-owner", "", "owner-pass")
        cls.staff = save_staff(actor=cls.owner, account=None, assignments={
            ("automex", Role.INQUIRY_MANAGER), ("infinity", Role.EDITOR),
        }, data={"email": "reports@example.test", "first_name": "Reports", "last_name": "Test",
                 "is_active": True, "temporary_password": "staff-reports-pass"})
        auto, infinity = (Brand.objects.get(pk=code) for code in ("automex", "infinity"))

        def make(brand, locale, title, translation=None):
            root = brand.branches.get(page__locale__language_code=locale).page
            page = create_page(actor=cls.owner, parent=root, kind=PageKind.HOME, title=title, translation=translation)
            publish(page, cls.owner)
            return page

        make(auto, "en", "Automex private publishing title")
        default = make(infinity, "prs", "Infinity Default")
        pashto = make(infinity, "ps", "Infinity Pashto", translation=default)
        unpublish(pashto, cls.owner)
        make(infinity, "en", "Infinity English", translation=default)
        about = create_page(actor=cls.owner, parent=default, kind=PageKind.ABOUT, title="Infinity About")
        publish(about, cls.owner)
        branch = infinity.branches.get(page__locale__language_code="prs")
        settings = LocaleSettings.objects.create(branch=branch, live=False)
        save_draft(settings, cls.owner, {"seo_title": "Pending"})
        demo = Demo.objects.create(branch=branch, title="Infinity demo draft", live=False)
        save_draft(demo, cls.owner, {})
        save_draft(about, cls.owner, {"title": "Newest about draft"})

        recent = MONDAY - timedelta(weeks=4)
        saved_inquiry(auto, status=Inquiry.Status.CLOSED, created_at=recent - timedelta(weeks=1))
        saved_inquiry(auto, status=Inquiry.Status.IN_PROGRESS, created_at=recent - timedelta(microseconds=1))
        saved_inquiry(auto, name="Automex inquiry", created_at=recent)
        saved_inquiry(auto, assignee=cls.staff, created_at=MONDAY - timedelta(microseconds=1))
        saved_inquiry(auto, created_at=MONDAY)
        hidden = saved_inquiry(infinity, name="Infinity confidential inquiry", created_at=recent)
        NotificationJob.objects.filter(inquiry=hidden).update(status=NotificationJob.Status.FAILED)

    def dashboard(self):
        with patch("workspace.metrics.now", return_value=MONDAY + timedelta(hours=1)):
            return self.client.get(reverse("workspace_home"))

    def test_owner_counts_and_drilldowns_match(self):
        self.client.force_login(self.owner)
        response = self.dashboard()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["workspace_brand"], "automex")
        content = response.context["dashboard_content"]
        self.assertEqual([(row["brand"], row["locale"], row["total"]) for row in content["locales"]],
                         [("Automex", "English", 1)])
        self.assertEqual(content["missing"], [])
        self.assertEqual(content["drafts"], [])
        inquiry = response.context["dashboard_inquiries"]
        self.assertEqual((inquiry["new"], inquiry["unassigned"]), (3, 2))
        self.assertContains(response, 'class="dashboard-summary-link"', count=3)
        self.assertContains(response, "2 awaiting assignment", count=1)
        self.assertNotContains(response, "By language")
        self.assertNotContains(response, "View failed deliveries")
        self.assertNotContains(response, "Infinity confidential inquiry")
        self.assertNotContains(response, "Missing translations")
        self.assertNotContains(response, "Inquiries by brand")
        self.assertContains(response, "Needs attention", count=1)
        self.assertContains(response, "Automex inquiry", count=1)
        self.assertContains(response, "Inquiries over time", count=1)
        self.assertContains(response, "Recent publishing activity", count=1)
        current, previous = inquiry["trend"]["periods"]
        self.assertEqual(current["total"], 2)
        self.assertEqual(previous["total"], 2)
        self.assertEqual([count for _, count in current["buckets"]], [1, 0, 0, 1])
        self.assertEqual((current["start"], current["end"]), (MONDAY - timedelta(weeks=4), MONDAY - timedelta(days=1)))
        self.assertEqual((previous["start"], previous["end"]),
                         (MONDAY - timedelta(weeks=8), MONDAY - timedelta(weeks=4, days=1)))
        self.assertContains(response, "Nov 2, 2026 – Nov 29, 2026")
        self.assertContains(response, "Assigned to <bdi>Reports Test</bdi>")
        document = BeautifulSoup(response.content, "html.parser")
        panels = document.select(".dashboard > section, .dashboard > div")
        self.assertEqual([panel["class"][-1] for panel in panels],
                         ["dashboard-attention", "dashboard-metrics", "dashboard-inquiries", "dashboard-publishing"])
        inquiry_panels = document.select(".dashboard-inquiries > section")
        self.assertEqual([panel["aria-labelledby"] for panel in inquiry_panels],
                         ["dashboard-trend-heading", "dashboard-recent-inquiries"])
        for field in ("new", "unassigned"):
            linked = self.client.get(inquiry[f"{field}_url"])
            self.assertEqual(linked.context["page_obj"].paginator.count, inquiry[field])

        combined = self.client.get(reverse("workspace_inbox"), {"brand": "all"})
        self.assertContains(combined, "Automex inquiry")
        self.assertContains(combined, "Infinity confidential inquiry")
        self.assertEqual(self.client.session["active_brand"], "automex")

        self.client.post(reverse("workspace_select_brand"), {"brand": "infinity"})
        scoped = self.dashboard()
        self.assertEqual(scoped.context["workspace_brand"], "infinity")
        self.assertNotContains(scoped, "Automex inquiry")
        self.assertContains(scoped, "Infinity confidential inquiry", count=1)
        self.assertContains(scoped, "Missing translations", count=1)
        self.assertNotContains(scoped, "Recent inquiries")
        self.assertContains(scoped, "1 failed notification email", count=1)
        failures = self.client.get(scoped.context["dashboard_inquiries"]["failed_url"])
        self.assertEqual(failures.context["page_obj"].paginator.count, 1)
        self.assertContains(scoped, reverse("workspace_inquiry_detail", args=[Inquiry.objects.get(name="Infinity confidential inquiry").pk]))
        self.assertContains(scoped, "By language", count=1)
        content = scoped.context["dashboard_content"]
        self.assertEqual([(row["brand"], row["locale"], row["total"]) for row in content["locales"]],
                         [("Infinity", "Dari", 2), ("Infinity", "Pashto", 0), ("Infinity", "English", 1)])
        self.assertEqual(len(content["missing"]), 3)
        self.assertEqual({row["title"] for row in content["drafts"]},
                         {"Infinity Pashto", "Newest about draft", "Infinity demo draft", str(LocaleSettings.objects.get())})
        for key in ("live", "missing", "drafts"):
            linked = self.client.get(reverse("workspace_dashboard_records", args=[key]))
            self.assertEqual(linked.context["records"], content[key])

    def test_attention_counts_all_failures_and_previews_only_the_latest_four(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("workspace_select_brand"), {"brand": "infinity"})
        brand = Brand.objects.get(pk="infinity")
        for index in range(5):
            inquiry = saved_inquiry(brand, name=f"Sample failed email {index}", created_at=MONDAY + timedelta(minutes=index))
            NotificationJob.objects.filter(inquiry=inquiry).update(status=NotificationJob.Status.FAILED)

        response = self.dashboard()
        metrics = response.context["dashboard_inquiries"]
        self.assertEqual(metrics["failed_count"], 6)
        self.assertEqual([item.name for item in metrics["failed"]], [f"Sample failed email {i}" for i in range(4, 0, -1)])
        self.assertContains(response, "6 failed notification emails", count=1)
        self.assertNotContains(response, "Recent inquiries")
        inbox = self.client.get(metrics["failed_url"])
        self.assertEqual(inbox.context["page_obj"].paginator.count, 6)

    def test_recent_inquiries_previews_five_and_links_to_the_full_inbox(self):
        self.client.force_login(self.owner)
        automex = Brand.objects.get(pk="automex")
        for index in range(6):
            saved_inquiry(automex, name=f"Recent inquiry sample {index}", created_at=MONDAY + timedelta(minutes=index + 1))

        response = self.dashboard()
        inquiries = response.context["dashboard_inquiries"]
        self.assertEqual([record.name for record in inquiries["recent"]],
                         [f"Recent inquiry sample {index}" for index in range(5, 0, -1)])
        self.assertNotContains(response, "Recent inquiry sample 0")
        self.assertContains(response, "View all inquiries")
        inbox = self.client.get(inquiries["inbox_url"])
        self.assertContains(inbox, "Recent inquiry sample 0")

    def test_empty_inbox_still_shows_the_chart_on_the_zero_baseline(self):
        self.client.force_login(self.owner)
        Inquiry.objects.filter(brand_id="automex").delete()
        response = self.dashboard()
        self.assertContains(response, "No inquiries yet.", count=1)
        self.assertNotContains(response, "Needs attention")
        self.assertContains(response, "Inquiries over time")
        self.assertContains(response, '<polyline class="trend-current" points="0,100 100,100 200,100 300,100"></polyline>', html=True)
        self.assertContains(response, "0 prior period")
        self.assertContains(response, "Unpublished changes", count=1)

    def test_inquiry_chart_intervals_include_current_day_month_and_year(self):
        self.client.force_login(self.owner)
        auto = Brand.objects.get(pk="automex")
        rollover = datetime(2027, 1, 1, tzinfo=UTC)
        saved_inquiry(auto, created_at=rollover - timedelta(microseconds=1))
        saved_inquiry(auto, created_at=rollover)
        saved_inquiry(auto, created_at=rollover + timedelta(hours=4))
        home = reverse("workspace_home")
        with patch("workspace.metrics.now", return_value=rollover + timedelta(hours=1)):
            for key, label, buckets, earliest, last_counts in (
                ("day", "Day", 7, rollover - timedelta(days=6), [1, 1]),
                ("month", "Month", 6, datetime(2026, 8, 1, tzinfo=UTC), [1, 1]),
                ("year", "Year", 5, datetime(2023, 1, 1, tzinfo=UTC), [6, 1]),
            ):
                with self.subTest(interval=key):
                    response = self.client.get(home, {"period": key})
                    trend = response.context["dashboard_inquiries"]["trend"]
                    current, = trend["periods"]
                    self.assertEqual(len(current["buckets"]), buckets)
                    self.assertEqual(current["start"], earliest)
                    self.assertEqual(current["end"], rollover)
                    self.assertEqual([total for _, total in current["buckets"][-2:]], last_counts)
                    self.assertContains(response, f'aria-current="page">{label}</a>')
                    self.assertNotContains(response, 'class="trend-comparison"')
                    self.assertContains(response, "#dashboard-inquiry-chart", count=4)
            invalid = self.client.get(home, {"period": "hour"})
            self.assertEqual(invalid.context["dashboard_inquiries"]["trend"]["interval"], "week")

    def test_mixed_roles_and_brand_switch_do_not_leak_metrics(self):
        self.client.force_login(self.staff)
        response = self.dashboard()
        self.assertContains(response, "<h2>New inquiries</h2>", count=1, html=True)
        self.assertNotContains(response, "Infinity confidential inquiry")
        self.assertNotContains(response, "Automex private publishing title")
        self.assertNotContains(response, "Recent publishing activity")
        self.assertNotContains(response, "New page")
        self.assertEqual(response.context["dashboard_inquiries"]["new"], 3)

        choose = reverse("workspace_select_brand")
        drill = reverse("workspace_dashboard_records", args=["live"])
        self.assertEqual(self.client.get(drill).status_code, 403)
        self.client.post(choose, {"brand": "infinity"})
        scoped = self.dashboard()
        self.assertNotContains(scoped, "New inquiries")
        self.assertNotContains(scoped, "Group inquiries by")
        self.assertNotContains(scoped, "View failed deliveries")
        self.assertContains(scoped, reverse("workspace_add", args=["page", "infinity"]))
        self.assertNotContains(scoped, reverse("workspace_add", args=["page", "automex"]))
        self.assertEqual(len(scoped.context["dashboard_content"]["live"]), 3)
        self.assertEqual(self.client.get(drill).status_code, 200)
        self.assertEqual(self.client.get(reverse("workspace_inbox"), {"brand": "infinity"}).status_code, 403)

    def test_listing_requires_explicit_workspace_switch_for_mixed_roles(self):
        self.client.force_login(self.staff)
        choose = reverse("workspace_select_brand")
        pages = reverse("workspace_records", args=["pages"])
        inbox = reverse("workspace_inbox")
        self.client.post(choose, {"brand": "automex"})
        self.assertNotContains(self.dashboard(), f'href="{pages}"')
        blocked = self.client.get(pages)
        self.assertContains(blocked, "Switch to Infinity", status_code=403)
        self.assertNotContains(blocked, 'Infinity Default', status_code=403)
        self.assertEqual(self.client.session["active_brand"], "automex")
        filtered = self.client.get(pages, {"brand": "infinity"})
        self.assertContains(filtered, "Switch workspace to Infinity")
        self.assertEqual(self.client.session["active_brand"], "automex")

        self.assertRedirects(self.client.post(choose, {"brand": "infinity", "section": "pages"}), pages)
        self.assertEqual(self.client.session["active_brand"], "infinity")
        self.assertNotContains(self.dashboard(), f'href="{inbox}"')
        self.assertContains(self.client.get(inbox), "Switch to Automex", status_code=403)
        self.assertEqual(self.client.get(inbox, {"brand": "infinity"}).status_code, 403)
        self.assertRedirects(self.client.post(choose, {"brand": "automex", "section": "inquiries"}), inbox)
        self.assertContains(self.client.get(inbox), "Automex inquiry")
