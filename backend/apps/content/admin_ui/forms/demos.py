from apps.brands.registry import LANGUAGES
from apps.content.admin_ui.forms.editorial import EditorialForm
from apps.content.admin_ui.widgets import MediaChoiceSelect
from apps.content.models import Demo, MediaAsset
from django import forms


class DemoForm(EditorialForm):
    def setup(self):
        self.simple("title", forms.CharField(max_length=180))
        self.simple("caption", forms.CharField(required=False, max_length=220))
        self.simple("description", forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3})))
        self.simple("origin", forms.ChoiceField(choices=Demo.Origin.choices))
        self.simple("approval_reference", forms.CharField(required=False, max_length=220))
        self.groups.append(("Demo details and permission", [self[name] for name in self.simple_fields]))
        media = MediaAsset.objects.filter(brand_id=self.draft.brand_id).order_by("title")
        self.media_count = min(16, len(self.draft.media_items) + 1)
        for index in range(self.media_count):
            original = self.draft.media_items[index] if index < len(self.draft.media_items) else {}
            prefix = f"asset_{index}"
            fields = [
                self.field(prefix, forms.ModelChoiceField(queryset=media.exclude(kind=MediaAsset.Kind.CAPTIONS),
                           required=False, label="Media asset", widget=MediaChoiceSelect(attrs={"data-picker": "Media files", "data-upload-kinds": "image video"})), original.get("assetId")),
                self.field(f"{prefix}_alt", forms.CharField(required=False, label="Image alternative text"), original.get("alt")),
                self.field(f"{prefix}_decorative", forms.BooleanField(required=False, label="Decorative image"), original.get("decorative")),
                self.field(f"{prefix}_poster", forms.ModelChoiceField(queryset=media.filter(kind=MediaAsset.Kind.IMAGE),
                           required=False, label="Video poster", widget=MediaChoiceSelect(attrs={"data-picker": "Images", "data-upload-kinds": "image"})), original.get("posterId")),
                self.field(f"{prefix}_speech", forms.BooleanField(required=False, label="Video contains speech"), original.get("speech")),
            ]
            selected = {track["locale"]: track["assetId"] for track in original.get("tracks", [])}
            for code, display in LANGUAGES.items():
                fields.append(self.field(
                    f"{prefix}_{code}", forms.ModelChoiceField(queryset=media.filter(kind=MediaAsset.Kind.CAPTIONS), required=False,
                                                               label=f"{display} captions", widget=MediaChoiceSelect(attrs={
                                                                   "data-picker": "Captions", "data-upload-kinds": "captions",
                                                               })), selected.get(code),
                ))
            self.groups.append((f"Media {index + 1}", fields))
        self.set_copy_direction(self.draft.locale_code)

    def changes(self):
        changes = super().changes()
        changes["media_items"] = []
        data = self.cleaned_data
        for index in range(self.media_count):
            prefix = f"asset_{index}"
            asset = data[prefix]
            if not asset:
                continue
            poster = data[f"{prefix}_poster"]
            item = {"assetId": asset.pk, "alt": data[f"{prefix}_alt"], "decorative": data[f"{prefix}_decorative"]}
            if asset.kind == MediaAsset.Kind.VIDEO:
                item.update(posterId=poster.pk if poster else None, speech=data[f"{prefix}_speech"], tracks=[
                    {"assetId": track.pk, "locale": code, "label": name}
                    for code, name in LANGUAGES.items() if (track := data[f"{prefix}_{code}"])
                ])
            changes["media_items"].append(item)
        return changes
