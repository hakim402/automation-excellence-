from datetime import UTC, datetime, timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from django.core import mail
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.http import JsonResponse
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse
from PIL import Image
from wagtail.models import Site
from wagtail.users.models import UserProfile

from api.v1.scope import frontend_scope, resolve_scope
from apps.brands.models import AccessEvent, AdminLoginAttempt, Brand, Role
from apps.brands.permissions import can_edit, can_manage_inquiries, can_publish
from apps.brands.staff import save_staff
from workspace.login import ATTEMPT_LIMIT, REPEATED_RETRY_DELAY, RETRY_DELAY

TOKENS = {"automex": "sample-token-automex-0000000000000", "infinity": "sample-token-infinity-000000000000"}


@override_settings(
    FRONTEND_TOKENS=TOKENS,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class BrandScopeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_brands", verbosity=0)
        cls.owner = get_user_model().objects.create_superuser("owner", "owner@example.test", "owner-test-password")
        cls.staff = {}
        for name, assignments in {
            "editor": {("automex", Role.EDITOR)},
            "publisher": {("infinity", Role.PUBLISHER)},
            "inquiries": {("automex", Role.INQUIRY_MANAGER)},
            "combined": {("automex", Role.EDITOR), ("automex", Role.INQUIRY_MANAGER), ("infinity", Role.PUBLISHER)},
        }.items():
            cls.staff[name] = save_staff(actor=cls.owner, account=None, assignments=assignments, data={
                "email": f"{name}@example.test", "first_name": name, "last_name": "Test",
                "is_active": True, "temporary_password": "unique-test-password",
            })

    def test_wagtail_sites_and_locale_trees(self):
        call_command("setup_brands", verbosity=0)
        domains = set(Site.objects.filter(brand__isnull=False).values_list("hostname", flat=True))
        self.assertEqual(domains, {"automex.tech", "infinity-solutions.pro"})
        keys = set()
        for code, expected in {"automex": {"en"}, "infinity": {"en", "prs", "ps"}}.items():
            brand = Brand.objects.get(code=code)
            branches = list(brand.branches.select_related("page__locale"))
            self.assertEqual({branch.page.locale.language_code for branch in branches}, expected)
            self.assertEqual(len({branch.page.translation_key for branch in branches}), 1)
            self.assertTrue(all(branch.page.get_parent().pk == brand.site.root_page_id for branch in branches))
            keys.add(branches[0].page.translation_key)
        self.assertEqual(len(keys), 2)

    def test_frontend_credentials_resolve_brand_and_locale(self):
        @frontend_scope
        def scoped_view(request):
            brand, error = resolve_scope(request, request.GET.get("locale"))
            return error if error is not None else JsonResponse({"brand": brand.pk})

        factory = RequestFactory()
        for brand, locales in {"automex": ["en"], "infinity": ["en", "prs", "ps"]}.items():
            for locale in locales:
                request = factory.get("/api/v1/site/", {"locale": locale}, HTTP_AUTHORIZATION=f"Bearer {TOKENS[brand]}")
                self.assertJSONEqual(scoped_view(request).content, {"brand": brand})
        base = reverse("api_v1:site")
        unauth = self.client.get(base, {"locale": "en"})
        self.assertEqual(unauth.status_code, 401)
        self.assertEqual(unauth.json(), {"code": "unauthorized", "fields": {}})
        for locale, status in [("ps", 403), ("prs", 403), ("xx", 400)]:
            reject = self.client.get(base, {"locale": locale}, HTTP_AUTHORIZATION=f"Bearer {TOKENS['automex']}")
            self.assertEqual(reject.status_code, status)

    def test_workspace_visibility_and_direct_urls(self):
        home = reverse("workspace_home")
        choose = reverse("workspace_select_brand")
        infinity = reverse("workspace_brand_details", args=["infinity"])
        self.client.force_login(self.staff["editor"])
        self.assertContains(self.client.get(home), "Automex")
        self.assertNotContains(self.client.get(home), "All brands")
        self.assertNotContains(self.client.get(home), "Users &amp; Access")
        self.assertEqual(self.client.get(infinity).status_code, 403)
        self.assertEqual(self.client.post(choose, {"brand": "infinity"}).status_code, 403)
        self.assertEqual(self.client.post(choose, {"brand": "all"}).status_code, 403)
        self.assertEqual(self.client.get(reverse("workspace_staff_list")).status_code, 403)
        self.assertEqual(self.client.post(reverse("workspace_staff_add"), {"roles_infinity": Role.PUBLISHER}).status_code, 403)
        self.assertEqual(self.client.get(reverse("wagtailadmin_explore_root")).status_code, 403)
        self.assertEqual(self.client.get(reverse("wagtailadmin_account")).status_code, 200)

        self.client.force_login(self.staff["publisher"])
        self.assertEqual(self.client.get(home).context["workspace_brand"], "infinity")
        self.assertEqual(self.client.post(choose, {"brand": "automex"}).status_code, 403)

        self.client.force_login(self.staff["combined"])
        default = self.client.get(home)
        self.assertEqual(default.context["workspace_brand"], "automex")
        self.assertContains(default, "New inquiries")
        self.assertContains(default, "Unpublished changes")
        self.assertEqual(self.client.post(choose, {"brand": "infinity"}).status_code, 302)
        infinity_only = self.client.get(home)
        self.assertContains(infinity_only, "Unpublished changes")
        self.assertNotContains(infinity_only, "New inquiries")
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(infinity).status_code, 200)
        self.assertEqual(self.client.get(reverse("workspace_staff_list")).status_code, 200)

    def test_workspace_shell_brand_and_account_navigation(self):
        self.client.force_login(self.owner)
        home = reverse("workspace_home")
        account = reverse("wagtailadmin_account")
        logout = reverse("wagtailadmin_logout")
        session = self.client.session
        session["active_brand"] = "all"
        session.save()
        document = BeautifulSoup(self.client.get(home).content, "html.parser")
        self.assertEqual(self.client.session["active_brand"], "automex")
        self.assertEqual(self.client.post(reverse("workspace_select_brand"), {"brand": "all"}).status_code, 403)
        wordmark = document.select_one(".workspace-product .wordmark")
        self.assertEqual(wordmark.get_text(strip=True), "Automex")
        self.assertTrue(wordmark.img["src"].endswith("/images/brands/automex/mark.webp"))
        choices = document.select('.brand-picker button[name="brand"]')
        self.assertEqual([choice["value"] for choice in choices], ["automex", "infinity"])
        navigation = document.select_one("#workspace-navigation")
        self.assertEqual([link.get_text(strip=True) for link in navigation.select(":scope > a")], [
            "Dashboard", "Website Pages", "Services", "Work Demos", "Case Studies",
            "Media Library", "Inquiries", "Users & Access",
        ])
        header = document.select_one(".workspace-bar")
        self.assertEqual([child["class"][-1] for child in header.select(":scope > *")],
                         ["brand-picker", "workspace-account", "workspace-nav-toggle"])
        toggle = header.select_one(".workspace-nav-toggle")
        self.assertEqual(toggle.get_text(strip=True), "")
        self.assertEqual(toggle["aria-expanded"], "false")
        self.assertEqual(document.find(id=toggle["aria-controls"]).name, "dialog")
        self.assertIsNone(document.select_one(".workspace-sidebar .workspace-nav-toggle"))
        inquiries = navigation.find("a", href=reverse("workspace_inbox"))
        self.assertEqual(inquiries.find_next_sibling("a")["href"], reverse("workspace_staff_list"))
        footer = navigation.select_one(".workspace-nav-footer")
        settings_link = footer.find("a", href=reverse("workspace_brand_details", args=["automex"]))
        self.assertEqual(settings_link.get_text(strip=True), "Settings")
        self.assertIsNotNone(footer.select_one(f'form[method="post"][action="{logout}"] use[href="#workspace-icon-log-out"]'))
        menu = document.select_one(".workspace-account-menu")
        self.assertEqual(menu.select_one(f'a[href="{account}#account-profile-details"]').get_text(strip=True), "Profile")
        self.assertIsNone(menu.select_one(f'a[href="{account}"]'))
        self.assertTrue(menu.find("a", href=reverse("workspace_brand_details", args=["automex"])))

        for brand, name in (("automex", "Automex"), ("infinity", "Infinity")):
            self.client.post(reverse("workspace_select_brand"), {"brand": brand})
            document = BeautifulSoup(self.client.get(home).content, "html.parser")
            for selector in (".workspace-product .wordmark", ".workspace-drawer-controls .wordmark"):
                wordmark = document.select_one(selector)
                self.assertEqual(wordmark.get_text(strip=True), name)
                self.assertTrue(wordmark.img["src"].endswith(f"/images/brands/{brand}/mark.webp"))
            self.assertEqual(document.select_one(".brand-picker .workspace-brand-switch").get_text(strip=True), name)
            self.assertIsNotNone(document.select_one(
                f'.workspace-account-menu a[href="{reverse("workspace_brand_details", args=[brand])}"]'
            ))

    def test_users_and_access_is_an_owner_sidebar_section(self):
        self.client.force_login(self.owner)
        staff_url = reverse("workspace_staff_list")
        for brand in ("automex", "infinity"):
            with self.subTest(brand=brand):
                settings = self.client.get(reverse("workspace_brand_details", args=[brand]))
                self.assertEqual(settings.status_code, 200)
                document = BeautifulSoup(settings.content, "html.parser")
                links = document.find_all("a", href=staff_url)
                self.assertEqual(len(links), 1)
                self.assertEqual(links[0].find_parent("nav")["id"], "workspace-navigation")
                self.assertEqual(links[0].get_text(strip=True), "Users & Access")
                self.assertIsNotNone(links[0].select_one('use[href="#workspace-icon-people"]'))
                self.assertIsNone(links[0].get("aria-current"))

        staff = self.client.get(staff_url)
        self.assertEqual(staff.status_code, 200)
        document = BeautifulSoup(staff.content, "html.parser")
        self.assertEqual(document.select_one("main h1").get_text(strip=True), "Users & Access")
        self.assertIsNone(document.select_one('nav[aria-label="Settings sections"]'))
        self.assertIsNotNone(document.select_one(f'#workspace-navigation a[href="{staff_url}"][aria-current="page"]'))

        add = self.client.get(reverse("workspace_staff_add"))
        document = BeautifulSoup(add.content, "html.parser")
        self.assertIsNotNone(document.select_one(f'#workspace-navigation a[href="{staff_url}"][aria-current="location"]'))

    def test_staff_status_views_preserve_search_and_role(self):
        publisher = self.staff["publisher"]
        publisher.is_active = False
        publisher.save(update_fields=["is_active"])
        self.client.force_login(self.owner)
        staff_url = reverse("workspace_staff_list")
        response = self.client.get(staff_url, {"q": "publisher", "role": Role.PUBLISHER, "page": 2})
        document = BeautifulSoup(response.content, "html.parser")
        views = document.select_one('nav[aria-label="Users & Access views"]')
        self.assertEqual(views.select_one('a[aria-current="page"]').get_text(strip=True), "All users")
        links = {link.get_text(strip=True): link["href"] for link in views.find_all("a")}
        self.assertEqual(set(links), {"All users", "Active", "Inactive"})
        inactive_url = links["Inactive"]
        self.assertEqual(parse_qs(urlsplit(inactive_url).query), {
            "q": ["publisher"], "role": [Role.PUBLISHER], "status": ["inactive"],
        })

        inactive = self.client.get(f"{staff_url}{inactive_url}")
        self.assertContains(inactive, publisher.email)
        document = BeautifulSoup(inactive.content, "html.parser")
        views = document.select_one('nav[aria-label="Users & Access views"]')
        self.assertEqual(views.select_one('a[aria-current="page"]').get_text(strip=True), "Inactive")
        self.assertIsNotNone(document.select_one('form[role="search"] input[name="status"][value="inactive"]'))
        self.assertNotContains(self.client.get(f'{staff_url}{links["Active"]}'), publisher.email)

    def test_staff_directory_filters_roles_within_brand_and_keeps_view_on_edit(self):
        account = self.staff["combined"]
        self.client.force_login(self.owner)
        filters = {"q": "combined Test", "staff_brand": "infinity", "role": Role.PUBLISHER, "status": "active", "page": 1}
        directory = reverse("workspace_staff_list", query=filters)
        response = self.client.get(directory)
        row, = response.context["rows"]
        self.assertEqual([(entry["code"], entry["roles"]) for entry in row["access"]], [
            ("automex", "Editor, Inquiry Manager"), ("infinity", "Publisher"),
        ])
        wrong = reverse("workspace_staff_list", query={**filters, "staff_brand": "automex"})
        self.assertEqual(self.client.get(wrong).context["rows"], [])
        self.assertEqual(self.client.get(row["edit"]).context["return_url"], directory)
        self.assertRedirects(self.client.post(row["edit"], {
            "first_name": account.first_name, "last_name": account.last_name, "email": account.email,
            "is_active": "on", "roles_automex": [Role.EDITOR], "roles_infinity": [Role.PUBLISHER],
        }), directory)

        history = self.client.get(row["history"])
        self.assertEqual(history.context["return_url"], directory)
        self.assertContains(history, "Removed Automex · Inquiry Manager")
        self.assertContains(history, "Granted Infinity · Publisher")
        self.assertContains(history, "Password set")
        self.client.force_login(self.staff["publisher"])
        self.assertEqual(self.client.get(row["history"]).status_code, 403)

    def test_account_reuses_workspace_and_wagtail_updates(self):
        self.client.force_login(self.owner)
        account = reverse("wagtailadmin_account")
        photo_url = reverse("workspace_account_avatar")
        active = self.client.post(reverse("workspace_select_brand"), {"brand": "infinity"})
        self.assertEqual(active.status_code, 302)
        response = self.client.get(account)
        self.assertContains(response, 'data-brand="infinity"')
        self.assertContains(response, 'id="account-profile-details"')
        self.assertContains(response, 'href="/admin/account/?section=notifications"')
        self.assertNotContains(response, 'name="password-old_password"')
        profile = UserProfile.get_for_user(self.owner)
        payload = {
            "name_email-first_name": "Account",
            "name_email-last_name": "Owner",
            "name_email-email": self.owner.email,
            "locale-current_time_zone": "Asia/Kabul",
            "theme-theme": profile.theme,
            "theme-contrast": profile.contrast,
            "theme-density": profile.density,
            "password-new_password1": "account-change-test-right",
            "password-new_password2": "account-change-test-right",
        }
        invalid = self.client.post(account, {**payload, "password-old_password": "wrong-password"})
        self.assertContains(invalid, 'href="#id_password-old_password"')
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.first_name, "")

        self.enterContext(override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory())))
        with BytesIO() as photo:
            Image.new("RGB", (24, 24), "blue").save(photo, format="PNG")
            photo_bytes = photo.getvalue()
        upload = SimpleUploadedFile("profile.png", photo_bytes, content_type="image/png")
        changed = self.client.post(account, {
            **payload, "password-old_password": "owner-test-password", "avatar-avatar": upload,
        })
        self.assertRedirects(changed, account)
        self.owner.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(self.owner.first_name, "Account")
        self.assertEqual(profile.current_time_zone, "Asia/Kabul")
        self.assertFalse(profile.approved_notifications)
        self.assertTrue(self.owner.check_password("account-change-test-right"))
        self.assertContains(self.client.get(account), f'src="{photo_url}"')
        home = BeautifulSoup(self.client.get(reverse("workspace_home")).content, "html.parser")
        self.assertEqual(home.select_one(".account-control .workspace-avatar img")["src"], photo_url)
        photo = self.client.get(photo_url)
        self.assertEqual(photo.status_code, 200)
        self.assertEqual(photo["Content-Type"], "image/png")
        self.assertEqual(b"".join(photo.streaming_content), photo_bytes)

        remove = {key: value for key, value in payload.items() if not key.startswith("password-")}
        self.assertRedirects(self.client.post(account, {**remove, "avatar-avatar-clear": "on"}), account)
        profile.refresh_from_db()
        self.assertFalse(profile.avatar)
        self.client.force_login(self.staff["editor"])
        self.assertContains(self.client.get(account), 'data-brand="automex"')
        self.assertEqual(self.client.get(photo_url).status_code, 404)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        WAGTAILADMIN_BASE_URL="http://testserver",
    )
    def test_account_sections_save_independently_and_keep_their_route(self):
        self.client.force_login(self.owner)
        account = reverse("wagtailadmin_account")
        profile = UserProfile.get_for_user(self.owner)
        self.assertContains(self.client.get(account), "Sign-in ID")
        preferences = reverse("wagtailadmin_account", query={"section": "preferences"})
        security = reverse("wagtailadmin_account", query={"section": "security"})
        notifications = reverse("wagtailadmin_account", query={"section": "notifications"})
        original_notifications = (
            profile.submitted_notifications, profile.rejected_notifications, profile.updated_comments_notifications,
        )

        self.assertRedirects(self.client.post(account, {
            "account_section": "profile", "name_email-first_name": "Profile", "name_email-last_name": "Owner",
            "name_email-email": "new-owner@example.test", "locale-current_time_zone": "Asia/Kabul",
            "password-old_password": "wrong-test-password", "password-new_password1": "do-not-set-this",
        }), account)
        profile.refresh_from_db()
        self.owner.refresh_from_db()
        self.assertNotEqual(profile.current_time_zone, "Asia/Kabul")
        self.assertTrue(self.owner.check_password("owner-test-password"))
        self.assertEqual(self.owner.username, "owner")
        self.assertEqual(self.owner.email, "new-owner@example.test")

        page = self.client.get(preferences)
        self.assertContains(page, 'data-account-section="preferences" aria-current="page"')
        self.assertNotContains(page, 'name="name_email-email"')
        self.assertRedirects(self.client.post(preferences, {
            "account_section": "preferences", "locale-current_time_zone": "Asia/Kabul",
            "theme-theme": profile.theme, "theme-contrast": profile.contrast, "theme-density": profile.density,
            "name_email-email": "ignored@example.test",
        }), preferences)
        profile.refresh_from_db()
        self.owner.refresh_from_db()
        self.assertEqual(profile.current_time_zone, "Asia/Kabul")
        self.assertEqual(self.owner.email, "new-owner@example.test")
        self.assertEqual(original_notifications, (
            profile.submitted_notifications, profile.rejected_notifications, profile.updated_comments_notifications,
        ))

        self.assertContains(self.client.post(security, {
            "account_section": "security", "password-old_password": "owner-test-password",
        }), 'href="#id_password-new_password1"')
        invalid = self.client.post(security, {
            "account_section": "security", "password-old_password": "wrong-test-password",
            "password-new_password1": "scoped-test-password", "password-new_password2": "scoped-test-password",
        })
        self.assertContains(invalid, 'data-account-section="security" aria-current="page"')
        self.assertContains(invalid, 'href="#id_password-old_password"')
        self.assertRedirects(self.client.post(security, {
            "account_section": "security", "password-old_password": "owner-test-password",
            "password-new_password1": "scoped-test-password", "password-new_password2": "scoped-test-password",
        }), security)
        self.assertEqual(self.client.get(account).status_code, 200)

        self.assertRedirects(self.client.post(notifications, {
            "account_section": "notifications", "notifications-approved_notifications": "on",
            "locale-current_time_zone": "Pacific/Auckland",
        }), notifications)
        profile.refresh_from_db()
        self.assertTrue(profile.approved_notifications)
        self.assertEqual(profile.current_time_zone, "Asia/Kabul")
        self.assertEqual(self.client.post(account, {"account_section": "unknown"}).status_code, 404)

        self.client.logout()
        self.assertTrue(self.client.login(username="owner", password="scoped-test-password"))
        self.client.logout()
        self.client.post(reverse("wagtailadmin_password_reset"), {"email": "new-owner@example.test"})
        self.assertEqual(mail.outbox[0].to, ["new-owner@example.test"])

        self.client.force_login(self.staff["editor"])
        self.assertNotContains(self.client.get(account), "Sign-in ID")
        self.assertNotContains(self.client.get(account), 'data-account-section="notifications"')
        self.assertEqual(self.client.post(notifications, {"account_section": "notifications"}).status_code, 404)

    def test_role_matrix(self):
        expected = {
            "editor": ((True, False, False), (False, False, False)),
            "publisher": ((False, False, False), (True, True, False)),
            "inquiries": ((False, False, True), (False, False, False)),
            "combined": ((True, False, True), (True, True, False)),
            "owner": ((True, True, True), (True, True, True)),
        }
        for name, user in {**self.staff, "owner": self.owner}.items():
            for brand, roles in zip(("automex", "infinity"), expected[name]):
                with self.subTest(name=name, brand=brand):
                    self.assertEqual(
                        (can_edit(user, brand), can_publish(user, brand), can_manage_inquiries(user, brand)),
                        roles,
                    )

    def test_owner_assigns_and_revokes_staff_with_an_audit_event(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(reverse("workspace_staff_add")), "Add user")
        response = self.client.post(reverse("workspace_staff_add"), {
            "first_name": "New", "last_name": "Editor", "email": "new-editor@example.test",
            "temporary_password": "unrelated-password-29573", "is_active": "on",
            "roles_infinity": [Role.EDITOR],
        })
        self.assertRedirects(response, reverse("workspace_staff_list"))
        account = get_user_model().objects.get(email="new-editor@example.test")
        created = AccessEvent.objects.get(account=account)
        self.assertEqual(created.actor, self.owner)
        self.assertTrue(created.timestamp)
        self.assertEqual(created.changes["rolesAdded"], [["infinity", Role.EDITOR]])

        self.client.logout()
        sign_in = self.client.get(reverse("wagtailadmin_login"))
        self.assertContains(sign_in, "Sign in")
        self.assertContains(sign_in, "Website Admin")
        self.assertNotContains(sign_in, "images/brands/automex/logo.webp")
        self.assertNotContains(sign_in, "images/brands/infinity/logo.webp")
        self.assertNotContains(sign_in, "login-language")
        login = self.client.post(reverse("wagtailadmin_login"), {
            "username": account.username, "password": "unrelated-password-29573",
        })
        self.assertRedirects(login, reverse("workspace_home"))

        self.client.force_login(self.owner)
        response = self.client.post(reverse("workspace_staff_edit", args=[account.pk]), {
            "first_name": "New", "last_name": "Editor", "email": account.email, "is_active": "on",
        })
        self.assertEqual(response.status_code, 302)
        changed = AccessEvent.objects.get(account=account, action="changed")
        self.assertEqual(changed.changes["rolesRemoved"], [["infinity", Role.EDITOR]])
        account.refresh_from_db()
        self.assertFalse(account.has_perm("wagtailadmin.access_admin"))

    def test_branded_sign_in_validation_and_return_path(self):
        client = Client(enforce_csrf_checks=True)
        login_url = reverse("wagtailadmin_login")
        account_url = reverse("wagtailadmin_account")
        page = client.get(login_url, {"next": account_url})
        self.assertContains(page, f'name="next" value="{account_url}"')
        self.assertContains(page, reverse("wagtailadmin_password_reset"))
        token = client.cookies["csrftoken"].value
        post_data = {"csrfmiddlewaretoken": token, "next": account_url}

        missing = client.post(login_url, post_data)
        for field in ("username", "password"):
            with self.subTest(field=field):
                self.assertEqual(missing.context["form"].errors.as_data()[field][0].code, "required")
                self.assertContains(missing, f'aria-describedby="id_{field}_error"')
                self.assertContains(missing, f'id="id_{field}_error"')

        username = self.staff["editor"].username
        instant = datetime(2026, 12, 4, tzinfo=UTC)
        with patch("workspace.login.now", return_value=instant):
            invalid = client.post(login_url, {**post_data, "username": username, "password": "wrong-test-password"})
        self.assertEqual(invalid.context["form"].non_field_errors().as_data()[0].code, "invalid_login")
        self.assertContains(invalid, 'id="login-errors" role="alert"')
        self.assertContains(invalid, f'value="{username}"')
        self.assertNotContains(invalid, "wrong-test-password")

        with patch("workspace.login.now", return_value=instant + RETRY_DELAY):
            valid = client.post(login_url, {
                **post_data, "username": username, "password": "unique-test-password", "remember": "on",
            })
        self.assertRedirects(valid, account_url)
        self.assertFalse(client.session.get_expire_at_browser_close())
        self.assertEqual(client.get(reverse("workspace_brand_details", args=["infinity"])).status_code, 403)

    def test_sign_in_rejects_cross_origin_and_tokenless_posts_before_throttling(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("wagtailadmin_login")
        credentials = {"username": self.staff["editor"].username, "password": "unique-test-password"}
        client.get(url)
        self.assertEqual(client.post(url, credentials).status_code, 403)
        self.assertEqual(client.post(url, {
            **credentials, "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        }, HTTP_ORIGIN="https://unrelated.example.test").status_code, 403)
        self.assertFalse(AdminLoginAttempt.objects.exists())
        self.assertNotIn("_auth_user_id", client.session)

    def test_admin_login_cooldown_applies_across_sessions_and_allows_retry(self):
        url = reverse("wagtailadmin_login")
        editor = self.staff["editor"]
        credentials = {"username": editor.username, "password": "unique-test-password"}
        wrong = {**credentials, "password": "wrong-test-password"}
        first = Client()
        second = Client()
        instant = datetime(2026, 12, 4, tzinfo=UTC)
        with patch("workspace.login.now", return_value=instant) as clock:
            for attempt in range(ATTEMPT_LIMIT):
                self.assertEqual(first.post(url, wrong).status_code, 200)
                if attempt == 0:
                    early_retry = second.post(url, credentials)
                    self.assertEqual(early_retry.status_code, 429)
                    self.assertEqual(early_retry["Retry-After"], "3")
                if attempt < ATTEMPT_LIMIT - 1:
                    clock.return_value += RETRY_DELAY
            stored = AdminLoginAttempt.objects.get()
            self.assertNotIn(editor.username, stored.pk)

            response = second.post(url, credentials)
            self.assertContains(response, "Too many sign-in attempts.", status_code=429)
            self.assertEqual(response["Retry-After"], str(int(REPEATED_RETRY_DELAY.total_seconds())))
            self.assertNotContains(response, credentials["password"], status_code=429)
            self.assertNotIn("_auth_user_id", second.session)
            self.assertEqual(AdminLoginAttempt.objects.get().retry_at, stored.retry_at)

            clock.return_value += REPEATED_RETRY_DELAY
            self.assertRedirects(second.post(url, credentials), reverse("workspace_home"))
            self.assertFalse(AdminLoginAttempt.objects.exists())

    def test_admin_login_treats_identifier_as_data_and_unknown_names_also_cool_down(self):
        user = get_user_model().objects.create_superuser("review.o'neil", "", "test-review-password")
        url = reverse("wagtailadmin_login")
        client = Client()
        self.assertRedirects(client.post(url, {"username": user.username, "password": "test-review-password"}),
                             reverse("workspace_home"))
        client.logout()

        credentials = {"username": "unregistered-review-user", "password": "test-review-password"}
        response = client.post(url, credentials)
        self.assertEqual(response.context["form"].non_field_errors().as_data()[0].code, "invalid_login")
        self.assertEqual(client.post(url, credentials).status_code, 429)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        WAGTAILADMIN_BASE_URL="http://testserver",
    )
    def test_branded_password_reset_preserves_wagtail_flow(self):
        client = Client(enforce_csrf_checks=True)
        reset_url = reverse("wagtailadmin_password_reset")
        done_url = reverse("wagtailadmin_password_reset_done")
        complete_url = reverse("wagtailadmin_password_reset_complete")
        sign_in_url = reverse("wagtailadmin_login")
        account = self.staff["editor"]

        page = client.get(reset_url)
        self.assertTemplateUsed(page, "workspace/layouts/auth.html")
        self.assertContains(page, 'for="id_email"')
        self.assertContains(page, f'href="{sign_in_url}"')
        csrf = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        invalid_email = client.post(reset_url, {**csrf, "email": "invalid"})
        self.assertContains(invalid_email, 'id="id_email_error"')
        self.assertContains(invalid_email, 'aria-describedby="id_email_error"')

        unknown = client.post(reset_url, {**csrf, "email": "unknown@example.test"}, follow=True)
        self.assertRedirects(unknown, done_url)
        self.assertTemplateUsed(unknown, "workspace/layouts/auth.html")
        self.assertEqual(len(mail.outbox), 0)

        known = client.post(reset_url, {**csrf, "email": account.email}, follow=True)
        self.assertRedirects(known, done_url)
        self.assertHTMLEqual(unknown.content.decode(), known.content.decode())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [account.email])
        reset_link = next(line for line in mail.outbox[0].body.splitlines() if line.startswith("http://testserver/"))

        confirm = client.get(urlsplit(reset_link).path, follow=True)
        self.assertTemplateUsed(confirm, "workspace/layouts/auth.html")
        self.assertTrue(confirm.context["validlink"])
        self.assertContains(confirm, 'aria-describedby="id_new_password1_helptext"')
        self.assertContains(confirm, 'id="id_new_password1_helptext"')
        confirm_url = confirm.request["PATH_INFO"]
        password = "sample-new-password-418"
        invalid_password = client.post(confirm_url, {**csrf, "new_password1": password, "new_password2": "different"})
        self.assertContains(invalid_password, 'id="id_new_password2_error"')
        self.assertContains(invalid_password, 'aria-invalid="true"')
        self.assertNotContains(invalid_password, password)

        complete = client.post(confirm_url, {**csrf, "new_password1": password, "new_password2": password}, follow=True)
        self.assertRedirects(complete, complete_url)
        self.assertTemplateUsed(complete, "workspace/layouts/auth.html")
        self.assertContains(complete, f'href="{sign_in_url}"')
        used_link = client.get(urlsplit(reset_link).path)
        self.assertTemplateUsed(used_link, "workspace/layouts/auth.html")
        self.assertFalse(used_link.context["validlink"])
        self.assertContains(used_link, f'href="{reset_url}"')
        self.assertNotContains(used_link, 'name="new_password1"')
        self.assertTrue(client.login(username=account.username, password=password))
