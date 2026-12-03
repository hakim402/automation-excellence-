from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from django.core import mail
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.http import JsonResponse
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse
from wagtail.models import Site

from api.v1.scope import frontend_scope, resolve_scope
from brands.models import AccessEvent, Brand, Role
from brands.permissions import can_edit, can_manage_inquiries, can_publish
from brands.staff import save_staff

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
        self.assertContains(default, "Inquiry Manager")
        self.assertNotContains(default, "Publisher")
        self.assertEqual(self.client.post(choose, {"brand": "infinity"}).status_code, 302)
        infinity_only = self.client.get(home)
        self.assertContains(infinity_only, "Publisher")
        self.assertNotContains(infinity_only, "Inquiry Manager")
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
        self.assertIsNotNone(document.select_one("#wagtail-sidebar"))
        self.assertEqual([option["value"] for option in document.select("#workspace-brand option")],
                         ["automex", "infinity"])
        self.assertContains(self.client.get(home), reverse("workspace_inbox"))
        self.assertContains(self.client.get(home), reverse("workspace_staff_list"))
        self.assertContains(self.client.get(home), account)
        self.assertContains(self.client.get(home), logout)

        for brand, name in (("automex", "Automex"), ("infinity", "Infinity")):
            self.client.post(reverse("workspace_select_brand"), {"brand": brand})
            response = self.client.get(home)
            document = BeautifulSoup(response.content, "html.parser")
            self.assertEqual(document.select_one("#workspace-brand option[selected]").get_text(strip=True), name)
            self.assertContains(response, reverse("workspace_brand_details", args=[brand]))

    def test_users_and_access_is_an_owner_sidebar_section(self):
        self.client.force_login(self.owner)
        staff_url = reverse("workspace_staff_list")
        for brand in ("automex", "infinity"):
            response = self.client.get(reverse("workspace_brand_details", args=[brand]))
            self.assertContains(response, staff_url)
        self.assertContains(self.client.get(staff_url), "Users &amp; Access")
        self.client.force_login(self.staff["editor"])
        self.assertEqual(self.client.get(staff_url).status_code, 403)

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

    def test_account_uses_native_wagtail(self):
        self.client.force_login(self.owner)
        account = reverse("wagtailadmin_account")
        self.assertTemplateUsed(self.client.get(account), "wagtailadmin/account/account.html")
        self.client.force_login(self.staff["editor"])
        self.assertEqual(self.client.get(account).status_code, 200)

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
        self.assertTemplateUsed(sign_in, "wagtailadmin/login.html")
        self.assertNotContains(sign_in, "automex.webp")
        self.assertNotContains(sign_in, "infinity.webp")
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

    def test_native_sign_in_validation_and_return_path(self):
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

        username = self.staff["editor"].username
        invalid = client.post(login_url, {**post_data, "username": username, "password": "wrong-test-password"})
        self.assertEqual(invalid.context["form"].non_field_errors().as_data()[0].code, "invalid_login")
        self.assertContains(invalid, f'value="{username}"')
        self.assertNotContains(invalid, "wrong-test-password")

        valid = client.post(login_url, {
            **post_data, "username": username, "password": "unique-test-password", "remember": "on",
        })
        self.assertRedirects(valid, account_url)
        self.assertFalse(client.session.get_expire_at_browser_close())
        self.assertEqual(client.get(reverse("workspace_brand_details", args=["infinity"])).status_code, 403)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        WAGTAILADMIN_BASE_URL="http://testserver",
    )
    def test_native_password_reset_preserves_wagtail_flow(self):
        client = Client(enforce_csrf_checks=True)
        reset_url = reverse("wagtailadmin_password_reset")
        done_url = reverse("wagtailadmin_password_reset_done")
        complete_url = reverse("wagtailadmin_password_reset_complete")
        account = self.staff["editor"]

        page = client.get(reset_url)
        self.assertTemplateUsed(page, "wagtailadmin/account/password_reset/form.html")
        self.assertContains(page, 'for="id_email"')
        csrf = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
        invalid_email = client.post(reset_url, {**csrf, "email": "invalid"})
        self.assertTrue(invalid_email.context['form'].errors['email'])

        unknown = client.post(reset_url, {**csrf, "email": "unknown@example.test"}, follow=True)
        self.assertRedirects(unknown, done_url)
        self.assertTemplateUsed(unknown, "wagtailadmin/account/password_reset/done.html")
        self.assertEqual(len(mail.outbox), 0)

        known = client.post(reset_url, {**csrf, "email": account.email}, follow=True)
        self.assertRedirects(known, done_url)
        public_text = lambda response: BeautifulSoup(response.content, "html.parser").find("main").get_text(" ", strip=True)
        self.assertEqual(public_text(unknown), public_text(known))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [account.email])
        reset_link = next(line for line in mail.outbox[0].body.splitlines() if line.startswith("http://testserver/"))

        confirm = client.get(urlsplit(reset_link).path, follow=True)
        self.assertTemplateUsed(confirm, "wagtailadmin/account/password_reset/confirm.html")
        self.assertTrue(confirm.context["validlink"])
        confirm_url = confirm.request["PATH_INFO"]
        password = "sample-new-password-418"
        invalid_password = client.post(confirm_url, {**csrf, "new_password1": password, "new_password2": "different"})
        self.assertTrue(invalid_password.context['form'].errors['new_password2'])
        self.assertNotContains(invalid_password, password)

        complete = client.post(confirm_url, {**csrf, "new_password1": password, "new_password2": password}, follow=True)
        self.assertRedirects(complete, complete_url)
        self.assertTemplateUsed(complete, "wagtailadmin/account/password_reset/complete.html")
        used_link = client.get(urlsplit(reset_link).path)
        self.assertTemplateUsed(used_link, "wagtailadmin/account/password_reset/confirm.html")
        self.assertFalse(used_link.context["validlink"])
        self.assertNotContains(used_link, 'name="new_password1"')
        self.assertTrue(client.login(username=account.username, password=password))
