from apps.brands.registry import LANGUAGES
from apps.content.admin_ui.editorial_lists import editorial_value
from apps.content.admin_ui.forms.editorial import EditorialForm
from apps.content.admin_ui.rich_text import WorkspaceBodyField, WorkspaceDraftail
from apps.content.admin_ui.widgets import CreationSelect, DemoChoiceSelect, MediaChoiceSelect
from apps.content.catalog import ServiceKey
from apps.content.media import GALLERY_SLOTS, MEDIA_SLOTS
from apps.content.models import (
    ContentPage,
    Demo,
    HOME_SECTIONS,
    MediaAsset,
    PARENT_KIND,
    PageKind,
    VARIABLE_SLUGS,
    validate_rich_text_links,
)
from apps.content.pages import ordered_capabilities, ordered_services
from django import forms
from django.db.models import Case, IntegerField, When


SECTIONS = {"hero": "Hero", "services": "Services", "featuredWork": "Featured work", "contact": "Contact"}


SLOTS = {
    **SECTIONS, "featuredVideo": "Featured video", "servicePreview": "Media on the parent service",
    "demos": "Work demos", "cover": "Cover image", "media": "Gallery",
}


PLACEMENT_HELP = {
    (PageKind.HOME, "hero"): "Leave empty to use the brand artwork.",
    (PageKind.SERVICE, "hero"): "Choose the image or video shown at the top of the service page.",
    (PageKind.SERVICE, "featuredVideo"): "Also used as the hero when no hero media is selected.",
    (PageKind.CAPABILITY, "hero"): "Uses the first image or video in the example. Leave blank to use the first approved gallery asset.",
    (PageKind.CAPABILITY, "servicePreview"): "Uses the first image or video in the example. Leave blank to use the first approved gallery asset or the capability hero.",
    (PageKind.CAPABILITY, "demos"): "Choose the examples to show in the gallery on the capability detail page.",
}


PAGE_EDITOR_HEADINGS = {PageKind.SERVICE: "Service overview", PageKind.CAPABILITY: "Capability details", PageKind.CASE_STUDY: "Case study details"}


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
            if draft.kind in (PageKind.CAPABILITY, PageKind.CASE_STUDY):
                widget.attrs["data-inline-text-toolbar"] = ""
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
            if services:
                self.groups.append(("Service order", []))

        self.slot_keys = []
        slots = MEDIA_SLOTS.get(draft.kind, ())
        choices = Demo.objects.filter(branch__brand_id=draft.brand_id, branch__page__locale_id=draft.locale_id).order_by("title")
        first_media = {}
        case_media = {}
        if slots:
            if draft.kind == PageKind.CASE_STUDY:
                for demo in choices.select_related("latest_revision"):
                    items = demo.media_items if demo.live else editorial_value(demo, "media_items")
                    if items:
                        case_media[demo.pk] = [item["assetId"] for item in items]
                        first_media[demo.pk] = case_media[demo.pk][0]
            else:
                for pk, items in choices.values_list("pk", "media_items"):
                    if items:
                        first_media[pk] = items[0].get("assetId")
        library = MediaAsset.objects.filter(brand_id=draft.brand_id).order_by("title", "pk")
        asset_ids = set(first_media.values()) | {pk for items in case_media.values() for pk in items}
        assets = library.in_bulk(asset_ids)
        previews = {pk: assets.get(asset_id) for pk, asset_id in first_media.items()}
        cover_previews = {
            pk: next((asset for asset_id in items if (asset := assets.get(asset_id)) and asset.kind == MediaAsset.Kind.IMAGE), None)
            for pk, items in case_media.items()
        }
        page_media_fields = []
        for slot in slots:
            multiple = slot in GALLERY_SLOTS
            field_type = forms.ModelMultipleChoiceField if multiple else forms.ModelChoiceField
            initial = draft.media_slots.get(slot, [])
            widget = DemoChoiceSelect if multiple else MediaChoiceSelect
            label = "Hero media" if slot == "hero" else SLOTS[slot]
            if slot in home_fields and slot != "hero":
                label = f"{SECTIONS[slot]} media"
            help_text = PLACEMENT_HELP.get((draft.kind, slot), "")
            accepts_library_media = (slot == "hero" and draft.kind in (PageKind.HOME, PageKind.SERVICE)
                                    or slot == "featuredVideo" and draft.kind == PageKind.SERVICE)
            if accepts_library_media:
                kinds = [MediaAsset.Kind.VIDEO]
                if slot == "hero":
                    kinds.insert(0, MediaAsset.Kind.IMAGE)
                placement = self.library_placement_field(choices, library, kinds, previews, label, help_text)
            else:
                placement_choices = choices
                placement_previews = previews
                attrs = {"data-picker": "Work demos"}
                if draft.kind == PageKind.CASE_STUDY:
                    if slot == "cover":
                        attrs["data-picker-kind"] = "image"
                        placement_previews = cover_previews
                    elif initial:
                        placement_choices = choices.order_by(
                            Case(*(When(pk=pk, then=index) for index, pk in enumerate(initial)),
                                 default=len(initial), output_field=IntegerField()), "title", "pk",
                        )
                placement = field_type(queryset=placement_choices, required=False, label=label,
                                       help_text=help_text, widget=widget(attrs=attrs, previews=placement_previews))
            field = self.field(f"media_{slot}", placement, initial if multiple else next(iter(initial), None))
            if slot in home_fields:
                home_fields[slot].append(field)
            elif draft.kind in (PageKind.SERVICE, PageKind.CAPABILITY, PageKind.CASE_STUDY):
                page_media_fields.append(field)
            else:
                self.groups.append((label, [field]))
            self.slot_keys.append(slot)
        if draft.kind == PageKind.SERVICE:
            self.groups.extend([("Service media", page_media_fields), ("Capability order", [])])
        self.home_sections = [(SECTIONS[key], fields) for key, fields in home_fields.items()]
        if draft.kind == PageKind.CAPABILITY:
            self.groups.extend([("Capability media", page_media_fields), ("Quote action", [])])
        if draft.kind == PageKind.CASE_STUDY:
            self.groups.append(("Case study media", page_media_fields))
            related = forms.MultipleChoiceField(choices=ServiceKey.choices, required=False, widget=forms.CheckboxSelectMultiple)
            self.simple("related_service_keys", related)
            self.groups.append(("Related services", [self["related_service_keys"]]))
            self.simple("case_is_demo", forms.BooleanField(required=False, label="Label as a demo"))
            self.simple("case_permission", forms.CharField(max_length=220, required=False, label="Client publication permission",
                                                                     help_text="Required to publish client work."))
            self.groups.append(("Publication permission", [self["case_is_demo"], self["case_permission"]]))
        self.groups.append(("Search preview" if draft.kind == PageKind.HOME else "Search metadata",
                            [self["seo_title"], self["search_description"]]))
        self.set_copy_direction(draft.locale_code)

    def library_placement_field(self, demos, library, kinds, previews, label, help_text):
        records = {str(demo.pk): demo for demo in demos}
        demo_choices = [(key, demo.title) for key, demo in records.items()]
        choices = [("", "No media selected")]
        for kind in kinds:
            assets = []
            for asset in library.filter(kind=kind):
                key = f"{kind}:{asset.pk}"
                records[key] = asset
                assets.append((key, f"{asset.title} (uploaded {kind})"))
            if assets:
                choices.append((f"Uploaded {kind}s", assets))
        choices.append(("Work demos", demo_choices))
        return forms.TypedChoiceField(
            choices=choices, coerce=records.__getitem__, empty_value=None, required=False, label=label,
            help_text=(help_text if self.draft.kind == PageKind.SERVICE else
                       f"{help_text} For a library file, save a draft and review the new Work Demo before publishing."),
            widget=MediaChoiceSelect(attrs={"data-picker": "media", "data-upload-kinds": " ".join(kinds),
                                            "data-asset-keys": "typed"}, previews=previews, records=records),
        )

    def library_placements(self):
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
