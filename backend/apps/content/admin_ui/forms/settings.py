from apps.content.admin_ui.forms.editorial import EditorialForm
from apps.content.admin_ui.widgets import MediaChoiceSelect
from apps.content.models import BrandSettings, ContentPage, LocaleSettings, MediaAsset
from django import forms


class SettingsForm(EditorialForm):
    def setup(self):
        self.link_fields = {}
        if isinstance(self.draft, BrandSettings):
            self.simple("site_name", forms.CharField(max_length=100))
            self.simple("public_email", forms.EmailField(required=False))
            self.simple("public_phone", forms.CharField(required=False, max_length=50))
            images = MediaAsset.objects.filter(brand_id=self.draft.brand_id, kind=MediaAsset.Kind.IMAGE)
            logo = self.field("logo", forms.ModelChoiceField(queryset=images, required=False,
                              widget=MediaChoiceSelect(attrs={"data-picker": "Images", "data-upload-kinds": "image"})), self.draft.logo_asset_id)
            self.groups.append(("Public site details", [self[name] for name in self.simple_fields]))
            self.groups.append(("Brand assets", [logo]))
        elif isinstance(self.draft, LocaleSettings):
            self.simple("seo_title", forms.CharField(required=False, max_length=120))
            self.simple("seo_description", forms.CharField(required=False, max_length=240))
            self.groups.append(("Search defaults", [self[name] for name in self.simple_fields]))
            choices = ContentPage.objects.filter(
                brand_id=self.draft.brand_id, locale_id=self.draft.branch.page.locale_id,
            ).order_by("title")
            for name, heading in (("header_links", "Header navigation"), ("footer_links", "Footer navigation")):
                current = getattr(self.draft, name)
                fields = []
                indexes = range(min(16, len(current) + 2))
                self.link_fields[name] = list(indexes)
                for index in indexes:
                    initial = current[index] if index < len(current) else {}
                    fields.extend([
                        self.field(f"{name}_{index}_label", forms.CharField(required=False, label=f"Link {index + 1} label"),
                                   initial.get("label")),
                        self.field(f"{name}_{index}_page", forms.ModelChoiceField(queryset=choices, required=False,
                                   label=f"Link {index + 1} destination"), initial.get("pageId")),
                    ])
                self.groups.append((heading, fields))
            self.set_copy_direction(self.draft.branch.page.locale.language_code)

    def clean(self):
        data = super().clean()
        for name, indexes in self.link_fields.items():
            for index in indexes:
                label = f"{name}_{index}_label"
                if bool(data.get(label)) != bool(data.get(f"{name}_{index}_page")):
                    self.add_error(label, "Set both the link label and its destination.")
        return data

    def changes(self):
        changes = super().changes()
        if isinstance(self.draft, BrandSettings):
            logo = self.cleaned_data["logo"]
            changes["logo_asset_id"] = logo.pk if logo else None
        else:
            for name, indexes in self.link_fields.items():
                changes[name] = [
                    {"label": self.cleaned_data[f"{name}_{index}_label"], "pageId": page.pk}
                    for index in indexes if (page := self.cleaned_data[f"{name}_{index}_page"])
                ]
        return changes
