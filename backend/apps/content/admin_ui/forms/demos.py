from apps.brands.registry import LANGUAGES
from apps.content.admin_ui.forms.editorial import EditorialForm
from apps.content.admin_ui.widgets import MediaChoiceSelect
from apps.content.models import Demo, MediaAsset
from django import forms


class DemoForm(EditorialForm):
    media_limit = 16

    def setup(self):
        self.simple("title", forms.CharField(max_length=180))
        self.simple("caption", forms.CharField(required=False, max_length=220))
        self.simple("description", forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3})))
        self.simple("origin", forms.ChoiceField(choices=Demo.Origin.choices))
        self.simple("approval_reference", forms.CharField(
            required=False, max_length=220, help_text="Required to publish client work.",
        ))
        self.groups.append(("Demo details and permission", [self[name] for name in self.simple_fields]))
        media = MediaAsset.objects.filter(brand_id=self.draft.brand_id).order_by("title")
        posted_slots = [index + 1 for index in range(self.media_limit) if f"asset_{index}" in self.data]
        self.media_count = min(self.media_limit, max(len(self.draft.media_items), max(posted_slots, default=0)))
        self.media_fields = []
        for index in range(self.media_count):
            original = self.draft.media_items[index] if index < len(self.draft.media_items) else {}
            self.media_fields.append(self.media_slot(self, f"asset_{index}", media, original))
        blank = forms.Form(label_suffix="")
        self.empty_media_fields = self.media_slot(blank, "asset__slot_", media, {})
        if self.draft.locale_code != "en":
            blank.fields["asset__slot__alt"].widget.attrs["dir"] = "rtl"
        self.set_copy_direction(self.draft.locale_code)

    @staticmethod
    def media_slot(form, prefix, media, original):
        selected = {track["locale"]: track["assetId"] for track in original.get("tracks", [])}

        def choice(queryset, label, picker, kinds):
            return forms.ModelChoiceField(
                queryset=queryset, required=False, label=label,
                widget=MediaChoiceSelect(attrs={"data-picker": picker, "data-upload-kinds": kinds}),
            )

        fields = [
            (prefix, choice(media.exclude(kind=MediaAsset.Kind.CAPTIONS), "Media file", "Media files", "image video"), original.get("assetId")),
            (f"{prefix}_alt", forms.CharField(required=False, label="Image alternative text"), original.get("alt")),
            (f"{prefix}_decorative", forms.BooleanField(required=False, label="Decorative image"), original.get("decorative")),
            (f"{prefix}_poster", choice(media.filter(kind=MediaAsset.Kind.IMAGE), "Video poster", "Images", "image"), original.get("posterId")),
            (f"{prefix}_speech", forms.BooleanField(required=False, label="Video contains speech"), original.get("speech")),
        ]
        captions = media.filter(kind=MediaAsset.Kind.CAPTIONS)
        for code, display in LANGUAGES.items():
            fields.append((f"{prefix}_{code}", choice(captions, f"{display} captions", "Captions", "captions"), selected.get(code)))
        for name, field, initial in fields:
            form.fields[name] = field
            form.initial[name] = initial
        return [form[name] for name, _, _ in fields]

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
