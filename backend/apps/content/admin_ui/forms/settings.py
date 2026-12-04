from collections import Counter

from apps.content.admin_ui.editorial_lists import page_state
from apps.content.admin_ui.forms.editorial import EditorialForm
from apps.content.admin_ui.widgets import MediaChoiceSelect
from apps.content.models import BrandSettings, ContentPage, MediaAsset, validate_page_links
from apps.content.pages import canonical_path, public_pages
from django import forms
from django.core.exceptions import ValidationError


NAVIGATION_FIELDS = {"header_links": "Header navigation", "footer_links": "Footer navigation"}
SEO_FIELDS = ("seo_title", "seo_description")
MAX_MENU_LINKS = 16


class SettingsForm(EditorialForm):
    def __init__(self, *args, section=None, **kwargs):
        self.section = section
        super().__init__(*args, **kwargs)

    def setup(self):
        if isinstance(self.draft, BrandSettings):
            self.simple("site_name", forms.CharField(max_length=100))
            self.simple("public_email", forms.EmailField(required=False))
            self.simple("public_phone", forms.CharField(required=False, max_length=50))
            images = MediaAsset.objects.filter(brand_id=self.draft.brand_id, kind=MediaAsset.Kind.IMAGE)
            logo = self.field("logo", forms.ModelChoiceField(
                queryset=images, required=False,
                widget=MediaChoiceSelect(attrs={"data-picker": "Images", "data-upload-kinds": "image"}),
            ), self.draft.logo_asset_id)
            self.groups.append(("Public site details", [self[name] for name in self.simple_fields]))
            self.groups.append(("Website logo", [logo]))
        elif self.section == "seo":
            self.simple("seo_title", forms.CharField(required=False, max_length=120, label="Default SEO title"))
            self.simple("seo_description", forms.CharField(
                required=False, max_length=240, label="Default meta description",
                widget=forms.Textarea(attrs={"rows": 3}),
            ))
            self.groups.append(("Search defaults", [self[name] for name in SEO_FIELDS]))
            self.set_copy_direction(self.draft.branch.page.locale.language_code)
        else:
            for name, heading in NAVIGATION_FIELDS.items():
                self.field(name, forms.JSONField(required=False, widget=forms.HiddenInput, label=heading),
                           getattr(self.draft, name))

    def navigation_pages(self):
        branch = self.draft.branch
        scope = ContentPage.objects.filter(brand_id=self.draft.brand_id, locale_id=branch.page.locale_id)
        available = {page.pk for page in public_pages(branch.brand, branch.page.locale.language_code)}
        return [
            {"id": page.pk, "title": page.title, "path": canonical_path(page), "status": page_state(page), "published": page.live,
             "live": page.pk in available}
            for page in scope.select_related("locale").order_by("title", "pk")
        ]

    def clean(self):
        data = super().clean()
        if self.section != "navigation":
            return data
        for name, heading in NAVIGATION_FIELDS.items():
            if name in self.errors:
                continue
            if name not in self.data or data[name] is None:
                self.add_error(name, f"Reload the editor to save {heading.lower()}.")
                continue
            links = data[name]
            original = getattr(self.draft, name)
            try:
                validate_page_links(links, brand=self.draft.brand_id, locale=self.draft.branch.page.locale_id)
                if len(links) > max(MAX_MENU_LINKS, len(original)):
                    raise ValidationError(f"Use up to {MAX_MENU_LINKS} links per menu.")
                existing = Counter(link["pageId"] for link in original)
                selected = Counter(link["pageId"] for link in links)
                if any(count > max(1, existing[page_id]) for page_id, count in selected.items()):
                    raise ValidationError("Choose each destination once per menu.")
                data[name] = [{"label": link["label"].strip(), "pageId": link["pageId"]} for link in links]
            except ValidationError as error:
                self.add_error(name, error)
        return data

    def changes(self):
        changes = super().changes()
        if isinstance(self.draft, BrandSettings):
            logo = self.cleaned_data["logo"]
            changes["logo_asset_id"] = logo.pk if logo else None
        elif self.section == "navigation":
            changes.update({name: self.cleaned_data[name] for name in NAVIGATION_FIELDS})
        return changes
