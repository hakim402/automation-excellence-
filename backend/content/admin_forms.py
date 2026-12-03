from django import forms
from django.urls import reverse

from brands.registry import LANGUAGES

from .admin_rich_text import WorkspaceBodyField, WorkspaceDraftail
from .catalog import ServiceKey
from .media import GALLERY_SLOTS, MEDIA_SLOTS
from .models import (
    HOME_SECTIONS, PARENT_KIND, BrandSettings, ContentPage, Demo, LocaleSettings, MediaAsset, PageKind,
    VARIABLE_SLUGS, validate_rich_text_links,
)
from .pages import ordered_capabilities, ordered_services

SECTIONS = {"hero": "Hero", "services": "Services", "featuredWork": "Featured work", "contact": "Contact"}
SLOTS = {
    **SECTIONS, "featuredVideo": "Featured video", "servicePreview": "Media on the parent service",
    "demos": "Work demos", "cover": "Cover image", "media": "Case study media",
}
PLACEMENT_HELP = {
    (PageKind.HOME, "hero"): "Choose a published Work Demo with an image or video. Leave blank to use the brand artwork.",
    (PageKind.SERVICE, "hero"): "Uses the first image or video in the example. Leave blank to use the featured video or the branded hero.",
    (PageKind.SERVICE, "featuredVideo"): "Supplies the hero when Hero media is empty.",
    (PageKind.CAPABILITY, "hero"): "Uses the first image or video in the example. Leave blank to use the first approved gallery asset.",
    (PageKind.CAPABILITY, "servicePreview"): "Uses the first image or video in the example. Leave blank to use the first approved gallery asset or the capability hero.",
    (PageKind.CAPABILITY, "demos"): "Choose the examples to show in the gallery on the capability detail page.",
}
PAGE_EDITOR_HEADINGS = {PageKind.SERVICE: "Service overview", PageKind.CAPABILITY: "Capability details", PageKind.CASE_STUDY: "Case study details"}


class MediaChoiceSelect(forms.Select):
    def __init__(self, attrs=None, *, previews=None, records=None):
        super().__init__(attrs)
        self.previews = previews or {}
        self.records = records or {}

    def create_option(self, *args, **kwargs):
        option = super().create_option(*args, **kwargs)
        value = option["value"]
        instance = getattr(value, "instance", None) or self.records.get(value)
        asset = instance if isinstance(instance, MediaAsset) else None
        if isinstance(instance, Demo):
            option["attrs"].update({"data-caption": instance.caption,
                                    "data-demo-url": reverse("workspace_editor", args=["demo", instance.pk])})
            asset = self.previews.get(instance.pk)
        if asset:
            option["attrs"].update({"data-kind": asset.kind, "data-preview": reverse("workspace_asset", args=[asset.pk])})
        return option


class DemoChoiceSelect(MediaChoiceSelect, forms.SelectMultiple):
    pass


class CreationSelect(forms.Select):
    def __init__(self, attrs, option_data):
        super().__init__(attrs)
        self.option_data = option_data

    def create_option(self, *args, **kwargs):
        option = super().create_option(*args, **kwargs)
        option["attrs"].update(self.option_data.get(str(option["value"]), {}))
        return option


class CreatePageForm(forms.Form):
    kind = forms.ChoiceField(label="Page type", choices=PageKind.choices, widget=forms.Select(attrs={"data-page-type": ""}))
    parent = forms.TypedChoiceField(label="Parent page", coerce=int)
    title = forms.CharField(label="Page title", max_length=255, widget=forms.TextInput(attrs={"dir": "auto"}))
    slug = forms.SlugField(
        label="URL slug", max_length=255, required=False, allow_unicode=True,
        help_text="Editable for service, capability, and case study pages.",
        widget=forms.TextInput(attrs={"dir": "ltr", "data-page-types": " ".join(sorted(VARIABLE_SLUGS))}),
    )
    service_key = forms.ChoiceField(
        label="Service", choices=[("", "Choose a service"), *ServiceKey.choices], required=False,
        widget=forms.Select(attrs={"data-page-types": PageKind.SERVICE}),
    )
    translation = forms.ModelChoiceField(
        label="Translation source", queryset=ContentPage.objects.none(), required=False,
        empty_label="No translation source", help_text="Choose an existing page to link this translation to.",
    )

    def __init__(self, *args, branch, source=None, **kwargs):
        super().__init__(*args, **kwargs)
        root = branch.page
        self.source = source
        pages = list(ContentPage.objects.filter(brand_id=branch.brand_id, locale_id=root.locale_id)
                     .only("title", "kind", "service_key", "path", "translation_key").order_by("path"))
        self.parents = {root.pk: root, **{page.pk: page for page in pages}}
        self.parent_types = {pk: {kind for kind in PageKind.values if PARENT_KIND.get(kind) == getattr(page, "kind", None)}
                             for pk, page in self.parents.items()}
        parents_by_path = {parent.path: parent.pk for parent in self.parents.values()}
        self.used_services = {pk: set() for pk in self.parents}
        for page in pages:
            parent_id = parents_by_path.get(page.path[:-page.steplen])
            if parent_id is None:
                continue
            if page.kind not in VARIABLE_SLUGS:
                self.parent_types[parent_id].discard(page.kind)
            if page.kind == PageKind.SERVICE:
                self.used_services[parent_id].add(page.service_key)
        for pk, used in self.used_services.items():
            if used == set(ServiceKey.values):
                self.parent_types[pk].discard(PageKind.SERVICE)

        parent_options = {
            str(pk): {"data-parent-types": " ".join(sorted(self.parent_types[pk])),
                      "data-parent-service": getattr(parent, "service_key", ""),
                      "data-available-services": " ".join(key for key in ServiceKey.values if key not in self.used_services[pk])}
            for pk, parent in self.parents.items()
        }
        self.fields["parent"].widget = CreationSelect({"data-page-parent": ""}, parent_options)
        self.fields["parent"].choices = [
            ("", "Choose a parent page"), (root.pk, f"{root.locale.get_display_name()} root"),
            *((page.pk, page.title) for page in pages),
        ]
        if not self.is_bound and "kind" not in self.initial:
            initial_kind = next((kind for kind in PageKind.values if any(kind in types for types in self.parent_types.values())), None)
            self.initial["kind"] = initial_kind
            matching = [pk for pk, types in self.parent_types.items() if initial_kind in types]
            if len(matching) == 1:
                self.initial["parent"] = matching[0]

        translation = self.fields["translation"]
        self.translation_parents = {}
        if len(branch.brand.definition.locales) == 1:
            translation.widget = forms.HiddenInput()
        else:
            possible = ContentPage.objects.filter(brand=branch.brand).exclude(locale_id=root.locale_id).select_related("locale")
            if source:
                translation.queryset = possible.filter(pk=source.pk)
                for field in ("parent", "kind", "translation"):
                    self.fields[field].disabled = True
                translation.empty_label = None
            else:
                source_keys = dict(possible.values_list("path", "translation_key"))
                by_key = {parent.translation_key: pk for pk, parent in self.parents.items()}
                candidates = possible.exclude(translation_key__in=[page.translation_key for page in pages])
                options = {}
                for candidate in candidates:
                    parent_id = root.pk if candidate.kind == PageKind.HOME else by_key.get(
                        source_keys.get(candidate.path[:-candidate.steplen])
                    )
                    if parent_id is None or candidate.kind not in self.parent_types[parent_id]:
                        continue
                    self.translation_parents[candidate.pk] = parent_id
                    options[str(candidate.pk)] = {"data-source-kind": candidate.kind, "data-source-parent": parent_id,
                                                   "data-source-service": candidate.service_key}
                translation.queryset = possible.filter(pk__in=self.translation_parents)
                translation.widget = CreationSelect({"data-page-translation": ""}, options)
            translation.queryset = translation.queryset.order_by("locale__language_code", "title")
            translation.label_from_instance = lambda page: f"{LANGUAGES[page.locale_code]} · {page.title}"

        if source and source.kind == PageKind.SERVICE:
            self.fields["service_key"].disabled = True

    def clean(self):
        data = super().clean()
        kind = data.get("kind")
        parent_id = data.get("parent")
        parent = self.parents.get(parent_id)
        matching_parent = kind and parent and PARENT_KIND.get(kind) == getattr(parent, "kind", None)
        if kind and parent and not matching_parent:
            self.add_error("parent", "Choose a parent for the selected page type.")
        if self.source:
            for name in ("kind", "parent", "translation"):
                value = self.data.get(name)
                if value is not None and value != str(self.initial[name]):
                    self.add_error(name, "Use the preselected value for this translation.")
        elif matching_parent and kind not in self.parent_types[parent_id]:
            self.add_error("parent", "This page type is already present under the selected parent.")

        if kind in VARIABLE_SLUGS and not data.get("slug"):
            if "slug" not in self.errors:
                self.add_error("slug", "Enter a URL slug.")
        elif kind and kind not in VARIABLE_SLUGS:
            data["slug"] = kind

        if kind == PageKind.CAPABILITY and getattr(parent, "kind", None) == PageKind.SERVICE:
            data["service_key"] = parent.service_key
        elif kind == PageKind.SERVICE:
            service = data.get("service_key")
            if not service and "service_key" not in self.errors:
                self.add_error("service_key", "Choose a service.")
            elif parent and service in self.used_services[parent_id] and not self.source:
                self.add_error("service_key", "This service already exists under the selected parent.")
        else:
            data["service_key"] = ""

        source = data.get("translation")
        if source and not self.source and (
            self.translation_parents.get(source.pk) != parent_id or source.kind != kind
            or source.service_key != data.get("service_key")
        ):
            self.add_error("translation", "Choose a translation source with the same parent, page type, and service.")
        return data


class EditorialForm(forms.Form):
    revision = forms.IntegerField(required=False, min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, record, draft, **kwargs):
        self.record = record
        self.draft = draft
        self.simple_fields = []
        self.groups = []
        super().__init__(*args, initial={"revision": record.latest_revision_id}, **kwargs)
        self.label_suffix = ""
        self.setup()

    def field(self, name, field, initial=None):
        self.fields[name] = field
        self.initial[name] = initial
        return self[name]

    def simple(self, name, field):
        self.simple_fields.append(name)
        self.field(name, field, getattr(self.draft, name))

    def changes(self):
        return {name: self.cleaned_data[name] for name in self.simple_fields}

    def set_copy_direction(self, locale):
        if locale != "en":
            for name, field in self.fields.items():
                if isinstance(field.widget, forms.TextInput | forms.Textarea) and name != "slug":
                    field.widget.attrs["dir"] = "rtl"


class PageEditorForm(EditorialForm):
    def setup(self):
        draft = self.draft
        title = {PageKind.SERVICE: "Service title", PageKind.CAPABILITY: "Capability title",
                 PageKind.CASE_STUDY: "Case study title"}.get(draft.kind, "Page title")
        self.simple("title", forms.CharField(label=title, max_length=255))
        if draft.kind in VARIABLE_SLUGS:
            self.simple("slug", forms.SlugField(max_length=255, allow_unicode=True))
        if draft.kind in {PageKind.SERVICE, PageKind.CAPABILITY, PageKind.CASE_STUDY}:
            summary = {PageKind.CAPABILITY: "Short description on the service page",
                       PageKind.CASE_STUDY: "Outcome summary"}.get(draft.kind, "Summary")
            self.simple("summary", forms.CharField(label=summary, required=False, widget=forms.Textarea(attrs={"rows": 2})))
        if draft.kind == PageKind.SERVICE:
            self.simple("goal", forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2})))
        if draft.kind != PageKind.HOME:
            body = {PageKind.CASE_STUDY: "Project story", PageKind.CAPABILITY: "Capability description",
                    PageKind.SERVICE: "Overview"}.get(draft.kind, "Page content")
            model_field = ContentPage._meta.get_field("body")
            widget = WorkspaceDraftail(features=model_field.features, attrs={
                "lang": draft.locale_code, "data-copy-direction": "ltr" if draft.locale_code == "en" else "rtl",
            })
            options = {}
            if draft.kind == PageKind.CAPABILITY:
                options["help_text"] = "Appears on the parent service and the capability detail page."
            self.simple("body", model_field.formfield(label=body, widget=widget, form_class=WorkspaceBodyField, **options))
        overview = [self[name] for name in self.simple_fields]
        self.simple("seo_title", forms.CharField(required=False, max_length=255, label="SEO title"))
        self.simple("search_description", forms.CharField(required=False, label="Meta description", widget=forms.Textarea(attrs={"rows": 2})))
        self.groups.append((PAGE_EDITOR_HEADINGS.get(draft.kind, "Page content"), overview))

        self.section_keys = []
        home_fields = {}
        if draft.kind == PageKind.HOME:
            candidates = ContentPage.objects.filter(brand_id=draft.brand_id, locale_id=draft.locale_id).order_by("title")
            for key in HOME_SECTIONS:
                section = draft.home_sections.get(key, {})
                action = section.get("action") or {}
                fields = [
                    self.field(f"{key}_heading", forms.CharField(required=False, label="Headline" if key == "hero" else "Heading"), section.get("heading")),
                    self.field(f"{key}_summary", forms.CharField(required=False, label="Introduction" if key == "hero" else "Summary",
                               widget=forms.Textarea(attrs={"rows": 2})), section.get("summary")),
                    self.field(f"{key}_label", forms.CharField(required=False, label="Link label"), action.get("label")),
                    self.field(f"{key}_page", forms.ModelChoiceField(queryset=candidates, required=False, label="Link to"),
                               action.get("pageId")),
                ]
                if key == "hero":
                    overview.extend(fields[:2])
                    fields = fields[2:]
                home_fields[key] = fields
                self.section_keys.append(key)
            self.groups.append(("Homepage sections", []))

        self.order_keys = {}
        self.order_rows = []
        self.order_field = None
        if draft.kind in (PageKind.SERVICE, PageKind.SERVICES):
            services = draft.kind == PageKind.SERVICES
            self.order_field = "service_order" if services else "capability_order"
            child_kind = PageKind.SERVICE if services else PageKind.CAPABILITY
            children = ContentPage.objects.child_of(draft).filter(kind=child_kind).order_by("path")
            ordered = ordered_services(draft, children) if services else ordered_capabilities(draft, children)
            for position, child in enumerate(ordered, 1):
                key = f"position_{child.pk}"
                self.order_keys[key] = child.service_key if services else child.capability_ref
                field = self.field(key, forms.IntegerField(label=f"Order for {child.title}", min_value=1, max_value=999,
                                                          required=not services), position)
                self.order_rows.append((child, field))
            self.groups.append(("Service order" if services else "Capability order", []))

        self.slot_keys = []
        slots = MEDIA_SLOTS.get(draft.kind, ())
        choices = Demo.objects.filter(branch__brand_id=draft.brand_id, branch__page__locale_id=draft.locale_id).order_by("title")
        first_media = {}
        if slots:
            for pk, items in choices.values_list("pk", "media_items"):
                if items:
                    first_media[pk] = items[0].get("assetId")
        assets = MediaAsset.objects.filter(brand_id=draft.brand_id).in_bulk(set(first_media.values())) if first_media else {}
        previews = {pk: assets.get(asset_id) for pk, asset_id in first_media.items()}
        videos = MediaAsset.objects.filter(brand_id=draft.brand_id, kind=MediaAsset.Kind.VIDEO).order_by("title", "pk")
        for slot in slots:
            multiple = slot in GALLERY_SLOTS
            field_type = forms.ModelMultipleChoiceField if multiple else forms.ModelChoiceField
            initial = draft.media_slots.get(slot, [])
            widget = DemoChoiceSelect if multiple else MediaChoiceSelect
            label = "Hero media" if slot == "hero" else SLOTS[slot]
            help_text = PLACEMENT_HELP.get((draft.kind, slot), "")
            accepts_video_upload = (slot == "hero" and draft.kind in (PageKind.HOME, PageKind.SERVICE)
                                    or slot == "featuredVideo" and draft.kind == PageKind.SERVICE)
            if accepts_video_upload:
                placement = self.video_placement_field(choices, videos, previews, label, help_text)
            else:
                placement = field_type(queryset=choices, required=False, label=label,
                                       help_text=help_text,
                                       widget=widget(attrs={"data-picker": "Work demos"}, previews=previews))
            field = self.field(f"media_{slot}", placement, initial if multiple else next(iter(initial), None))
            if slot in home_fields:
                home_fields[slot].append(field)
            else:
                group_index = next((index for index, group in enumerate(self.groups) if group[0] == "Capability order"), len(self.groups))
                self.groups.insert(group_index, (label, [field]))
            self.slot_keys.append(slot)
        self.home_sections = [(SECTIONS[key], fields) for key, fields in home_fields.items()]
        if draft.kind == PageKind.CAPABILITY:
            self.groups.append(("Quote action", []))
        if draft.kind == PageKind.CASE_STUDY:
            related = forms.MultipleChoiceField(choices=ServiceKey.choices, required=False)
            self.simple("related_service_keys", related)
            self.groups.append(("Related services", [self["related_service_keys"]]))
            self.simple("case_is_demo", forms.BooleanField(required=False, label="Label as a demo"))
            self.simple("case_permission", forms.CharField(max_length=220, required=False, label="Client publication permission"))
            self.groups.append(("Publication permission", [self["case_is_demo"], self["case_permission"]]))
        self.groups.append(("Search preview" if draft.kind == PageKind.HOME else "Search metadata",
                            [self["seo_title"], self["search_description"]]))
        self.set_copy_direction(draft.locale_code)

    def video_placement_field(self, demos, videos, previews, label, help_text):
        demo_choices = {str(demo.pk): demo for demo in demos}
        video_choices = {f"video:{video.pk}": video for video in videos}
        records = {**video_choices, **demo_choices}
        choices = [("", "---------")]
        if video_choices:
            choices.append(("Uploaded videos", [(key, f"{video.title} (uploaded video)") for key, video in video_choices.items()]))
        choices.append(("Work demos", [(key, demo.title) for key, demo in demo_choices.items()]))
        return forms.TypedChoiceField(
            choices=choices,
            coerce=records.__getitem__, empty_value=None, required=False, label=label,
            help_text=f"{help_text} Saving an uploaded video creates a Work Demo draft. "
                      "Add a caption and publish the demo before publishing the page.",
            widget=MediaChoiceSelect(attrs={"data-picker": "work demos and videos", "data-upload-kinds": "video", "data-upload-prefix": "video:"}, previews=previews, records=records),
        )

    def video_uploads(self):
        for slot in self.slot_keys:
            choice = self.cleaned_data[f"media_{slot}"]
            if isinstance(choice, MediaAsset):
                yield slot, choice

    def clean_body(self):
        body = self.cleaned_data["body"]
        validate_rich_text_links(body, self.draft)
        return body

    def clean(self):
        data = super().clean()
        for key in self.section_keys:
            if bool(data.get(f"{key}_label")) != bool(data.get(f"{key}_page")):
                self.add_error(f"{key}_label", "Set both the link label and its destination.")
        positions = [data.get(key) for key in self.order_keys]
        if any(position is not None for position in positions):
            for key in self.order_keys:
                if data.get(key) is None and key not in self.errors:
                    self.add_error(key, "Enter a position.")
            if None not in positions and len(set(positions)) != len(positions):
                raise forms.ValidationError("Choose a distinct number for each position.")
        return data

    def changes(self):
        data = self.cleaned_data
        changes = super().changes()
        if "body" not in self.data:
            changes.pop("body", None)
        if self.section_keys:
            changes["home_sections"] = {}
            for key in self.section_keys:
                page = data[f"{key}_page"]
                changes["home_sections"][key] = {
                    "heading": data[f"{key}_heading"], "summary": data[f"{key}_summary"],
                    "action": {"label": data[f"{key}_label"], "pageId": page.pk} if page else None,
                }
        if self.order_keys and all(data.get(key) is not None for key in self.order_keys):
            changes[self.order_field] = [self.order_keys[key] for key in sorted(self.order_keys, key=data.get)]
        if self.slot_keys:
            changes["media_slots"] = {}
            for key in self.slot_keys:
                choice = data[f"media_{key}"]
                if isinstance(choice, MediaAsset):
                    continue
                ids = [demo.pk for demo in choice] if key in GALLERY_SLOTS else [choice.pk] if choice else []
                if ids:
                    changes["media_slots"][key] = ids
        return changes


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


class MediaTitleForm(forms.Form):
    title = forms.CharField(max_length=180)


class UploadForm(MediaTitleForm):
    file = forms.FileField(help_text="JPEG, PNG, WebP, MP4, or WebVTT")
