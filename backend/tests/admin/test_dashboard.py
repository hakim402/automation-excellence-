from datetime import UTC, datetime, timedelta
from unittest.mock import patch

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
        with patch("workspace.metrics.timezone.now", return_value=MONDAY + timedelta(hours=1)):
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
        self.assertNotContains(response, "Inquiry delivery failures")
        self.assertNotContains(response, "Infinity confidential inquiry")
        self.assertNotContains(response, "Missing translations")
        self.assertNotContains(response, "Inquiries by brand")
        self.assertNotContains(response, "Needs attention")
        self.assertContains(response, "Automex inquiry", count=1)
        self.assertContains(response, "Inquiries over time", count=1)
        self.assertContains(response, "Recent publishing activity", count=1)
        self.assertEqual(inquiry["trend"]["current_total"], 2)
        self.assertEqual(inquiry["trend"]["previous_total"], 2)
        self.assertEqual([row["count"] for row in inquiry["trend"]["weeks"]], [1, 0, 0, 1])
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
        self.assertContains(scoped, "Inquiry delivery failures", count=1)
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

    def test_mixed_roles_and_brand_switch_do_not_leak_metrics(self):
        self.client.force_login(self.staff)
        response = self.dashboard()
        self.assertContains(response, "New inquiries", count=1)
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
        self.assertNotContains(scoped, "Inquiry delivery failures")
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
