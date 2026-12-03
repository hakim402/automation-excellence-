from uuid import uuid4

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from wagtail.models import Locale, Page, Site

from apps.brands.models import Brand, LocaleBranch
from apps.brands.registry import LANGUAGES, SITES


class Command(BaseCommand):
    help = "Create the configured Wagtail sites, their locale branches, and brand records."

    @transaction.atomic
    def handle(self, *args, **options):
        root = Page.get_first_root_node()
        starter = Site.objects.filter(hostname="localhost", port=80, site_name="").first()
        if starter and starter.root_page.slug == "home":
            starter.delete()

        for code, definition in SITES.items():
            existing = Brand.objects.select_related("site__root_page").filter(pk=code).first()
            if existing:
                site = existing.site
                brand_root = site.root_page
                if site.hostname != definition.hostname:
                    raise CommandError(f"Existing {code} site does not match the configured hostname.")
            else:
                locale = self.get_locale(definition.default_locale)
                if root.get_children().filter(slug=code).exists():
                    raise CommandError(f"A page already uses the reserved brand slug {code}.")
                brand_root = root.add_child(instance=Page(title=definition.name, slug=code, locale=locale))
                site = Site.objects.create(
                    hostname=definition.hostname,
                    site_name=definition.name,
                    port=443,
                    root_page=brand_root,
                    is_default_site=code == "automex" and not Site.objects.filter(is_default_site=True).exists(),
                )
                existing = Brand.objects.create(code=code, site=site)

            # Locale roots within a brand share translations, never across brands.
            branch_key = None
            for locale_code in definition.locales:
                locale = self.get_locale(locale_code)
                branch = existing.branches.select_related("page").filter(page__locale=locale).first()
                if branch:
                    if branch_key and branch.page.translation_key != branch_key:
                        raise CommandError(f"Inconsistent translation roots for {code}.")
                    branch_key = branch.page.translation_key
                    continue
                branch_key = branch_key or uuid4()
                if brand_root.get_children().filter(slug=locale_code).exists():
                    raise CommandError(f"An unregistered branch already uses {code}/{locale_code}.")
                page = brand_root.add_child(instance=Page(
                    title=f"{definition.name} · {LANGUAGES[locale_code]}",
                    slug=locale_code,
                    locale=locale,
                    translation_key=branch_key,
                ))
                LocaleBranch.objects.create(brand=existing, page=page)

            self.stdout.write(f"{site.hostname}: {', '.join(definition.locales)}")

    @staticmethod
    def get_locale(code):
        return Locale.objects.get_or_create(language_code=code)[0]
