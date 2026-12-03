from uuid import UUID

from bs4 import BeautifulSoup
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from wagtail.fields import RichTextField
from wagtail.models import DraftStateMixin, Page, RevisionMixin

from apps.brands.models import LocaleBranch

from .catalog import ServiceKey
from .storage import media_upload_path, private_media_storage

HOME_SECTIONS = ("hero", "services", "featuredWork", "contact")


class PageKind(models.TextChoices):
    HOME = "home", "Home"
    SERVICES = "services", "Services directory"
    SERVICE = "service", "Service"
    CAPABILITY = "capability", "Capability"
    WORK = "work", "Work directory"
    CASE_STUDY = "caseStudy", "Case study"
    ABOUT = "about", "About"
    CONTACT = "contact", "Contact"
    PRIVACY = "privacy", "Privacy"


PARENT_KIND = {
    PageKind.SERVICES: PageKind.HOME,
    PageKind.SERVICE: PageKind.SERVICES,
    PageKind.CAPABILITY: PageKind.SERVICE,
    PageKind.WORK: PageKind.HOME,
    PageKind.CASE_STUDY: PageKind.WORK,
    PageKind.ABOUT: PageKind.HOME,
    PageKind.CONTACT: PageKind.HOME,
    PageKind.PRIVACY: PageKind.HOME,
}
VARIABLE_SLUGS = {PageKind.SERVICE, PageKind.CAPABILITY, PageKind.CASE_STUDY}


def validate_page_links(links, *, brand, locale):
    ids = []
    if not isinstance(links, list):
        raise ValidationError("Enter a list of labeled page links.")
    for link in links:
        if (
            not isinstance(link, dict)
            or set(link) != {"label", "pageId"}
            or not isinstance(link["label"], str)
            or not link["label"].strip()
            or type(link["pageId"]) is not int
            or not 0 < link["pageId"] <= 2**63 - 1
        ):
            raise ValidationError("Each link needs a label and a page ID.")
        ids.append(link["pageId"])
    if ContentPage.objects.filter(pk__in=ids, brand_id=brand, locale_id=locale).count() != len(set(ids)):
        raise ValidationError("Select pages in the same brand and locale.")


def validate_rich_text_links(body, page):
    if "linktype" not in body:
        return
    links = []
    for tag in BeautifulSoup(body, "html.parser").find_all("a", linktype="page"):
        value = tag.get("id") or ""
        if not value.isascii() or not value.isdecimal() or len(value) > 19:
            raise ValidationError("Choose a valid page link.")
        links.append({"label": tag.get_text().strip() or "Page link", "pageId": int(value)})
    if links:
        validate_page_links(links, brand=page.brand_id, locale=page.locale_id)


class ContentPage(Page):
    brand = models.ForeignKey("brands.Brand", on_delete=models.PROTECT, editable=False)
    kind = models.CharField(max_length=20, choices=PageKind.choices, editable=False)
    service_key = models.CharField(max_length=24, choices=ServiceKey.choices, blank=True, editable=False)
    summary = models.TextField(blank=True)
    goal = models.TextField(blank=True)
    body = RichTextField(blank=True, features=["h2", "h3", "bold", "italic", "ol", "ul", "link"])
    home_sections = models.JSONField(default=dict, blank=True)
    capability_order = models.JSONField(default=list, blank=True)
    service_order = models.JSONField(default=list, blank=True)
    related_service_keys = models.JSONField(default=list, blank=True)
    media_slots = models.JSONField(default=dict, blank=True)
    case_is_demo = models.BooleanField(default=True)
    case_permission = models.CharField(max_length=220, blank=True)

    subpage_types = ["content.ContentPage"]
    is_creatable = False
    show_in_menus_default = False

    DRAFT_FIELDS = {"title", "slug", "seo_title", "search_description", "summary", "goal", "body", "media_slots"}
    KIND_FIELDS = {
        PageKind.HOME: {"home_sections"},
        PageKind.SERVICE: {"capability_order"},
        PageKind.SERVICES: {"service_order"},
        PageKind.CASE_STUDY: {"related_service_keys", "case_is_demo", "case_permission"},
    }

    @property
    def editable_fields(self):
        return self.DRAFT_FIELDS | self.KIND_FIELDS.get(self.kind, set())

    @property
    def locale_code(self):
        return self.locale.language_code

    @property
    def capability_ref(self):
        return str(self.translation_key) if self.kind == PageKind.CAPABILITY else None

    def clean(self):
        super().clean()
        parent = self.get_parent().specific if self.depth else None
        errors = {}
        if self.kind == PageKind.HOME:
            if not parent or not LocaleBranch.objects.filter(
                page_id=parent.pk, brand_id=self.brand_id, page__locale_id=self.locale_id
            ).exists():
                errors["kind"] = "Choose a locale branch in the same brand."
        elif (
            not isinstance(parent, ContentPage)
            or parent.kind != PARENT_KIND.get(self.kind)
            or parent.brand_id != self.brand_id
            or parent.locale_id != self.locale_id
        ):
            errors["kind"] = "Choose a parent of the required type in the same brand and locale."

        if self.kind not in VARIABLE_SLUGS and self.slug != self.kind:
            errors["slug"] = f'This page uses the fixed route "{self.kind}".'
        if self.kind in (PageKind.SERVICE, PageKind.CAPABILITY):
            if self.service_key not in ServiceKey.values:
                errors["service_key"] = "Choose a service from the catalog."
            elif self.kind == PageKind.CAPABILITY and getattr(parent, "service_key", None) != self.service_key:
                errors["service_key"] = "Use the same service as the parent."
            elif self.kind == PageKind.SERVICE and isinstance(parent, ContentPage) and ContentPage.objects.child_of(
                parent
            ).filter(kind=PageKind.SERVICE, service_key=self.service_key).exclude(pk=self.pk).exists():
                errors["service_key"] = "This service already exists in this locale."
        elif self.service_key:
            errors["service_key"] = "Only service and capability pages use a service key."

        try:
            validate_rich_text_links(self.body, self)
        except ValidationError as error:
            errors["body"] = error.messages
        if self.kind == PageKind.HOME:
            try:
                self.clean_home_sections()
            except ValidationError as error:
                errors["home_sections"] = error.messages
        if self.kind == PageKind.SERVICE:
            try:
                self.clean_capability_order()
            except ValidationError as error:
                errors["capability_order"] = error.messages
        if self.kind == PageKind.SERVICES:
            try:
                self.clean_service_order()
            except ValidationError as error:
                errors["service_order"] = error.messages
        if self.kind == PageKind.CASE_STUDY and (
            not isinstance(self.related_service_keys, list)
            or any(type(key) is not str or key not in ServiceKey.values for key in self.related_service_keys)
            or len(set(self.related_service_keys)) != len(self.related_service_keys)
        ):
            errors["related_service_keys"] = "Choose unique service keys from the catalog."
        from .media import validate_placements

        try:
            validate_placements(self, publishing=False)
        except ValidationError as error:
            errors["media_slots"] = error.messages
        if errors:
            raise ValidationError(errors)

    def validate_publication(self):
        from .media import validate_placements

        if self.kind == PageKind.CASE_STUDY and not self.case_is_demo and not self.case_permission.strip():
            raise ValidationError("Record the client's publication permission before publishing this case study.")
        validate_placements(self, publishing=True)

    def clean_home_sections(self):
        if not isinstance(self.home_sections, dict) or set(self.home_sections) - set(HOME_SECTIONS):
            raise ValidationError("Use the four Home sections.")
        actions = []
        for section in self.home_sections.values():
            if (
                not isinstance(section, dict)
                or set(section) - {"heading", "summary", "action"}
                or any(not isinstance(section.get(key, ""), str) for key in ("heading", "summary"))
            ):
                raise ValidationError("Each section needs text and may contain an action link.")
            if section.get("action") is not None:
                actions.append(section["action"])
        validate_page_links(actions, brand=self.brand_id, locale=self.locale_id)

    def clean_capability_order(self):
        if not isinstance(self.capability_order, list):
            raise ValidationError("Enter an ordered list of capability references.")
        if not self.capability_order:
            return
        try:
            refs = [UUID(ref) for ref in self.capability_order]
        except (TypeError, ValueError, AttributeError):
            raise ValidationError("Use valid capability references.") from None
        if len(set(refs)) != len(refs) or ContentPage.objects.child_of(self).filter(
            brand_id=self.brand_id, locale_id=self.locale_id, kind=PageKind.CAPABILITY, translation_key__in=refs,
        ).count() != len(refs):
            raise ValidationError("Order capabilities under this service once each.")
        self.capability_order = [str(ref) for ref in refs]


    def clean_service_order(self):
        order = self.service_order
        if (not isinstance(order, list) or any(not isinstance(key, str) or key not in ServiceKey.values for key in order)
                or len(set(order)) != len(order)):
            raise ValidationError("Enter an ordered list of unique service keys.")
        if order and ContentPage.objects.child_of(self).filter(
            brand_id=self.brand_id, locale_id=self.locale_id, kind=PageKind.SERVICE, service_key__in=order,
        ).count() != len(order):
            raise ValidationError("Order services in this directory once each.")


class PublicSettings(DraftStateMixin, RevisionMixin):
    class Meta:
        abstract = True


class BrandSettings(PublicSettings):
    brand = models.OneToOneField("brands.Brand", on_delete=models.PROTECT, editable=False)
    site_name = models.CharField(max_length=100)
    public_email = models.EmailField(blank=True)
    public_phone = models.CharField(max_length=50, blank=True)
    logo_asset = models.ForeignKey("content.MediaAsset", on_delete=models.PROTECT, null=True, blank=True)
    editable_fields = {"site_name", "public_email", "public_phone", "logo_asset_id"}

    def __str__(self):
        return f"{self.brand} site identity"

    def clean(self):
        super().clean()
        if self.logo_asset_id and not MediaAsset.objects.filter(
            pk=self.logo_asset_id, brand_id=self.brand_id, kind=MediaAsset.Kind.IMAGE,
        ).exists():
            raise ValidationError({"logo_asset": "Choose an image from this brand's library."})


class LocaleSettings(PublicSettings):
    branch = models.OneToOneField("brands.LocaleBranch", on_delete=models.PROTECT, editable=False)
    header_links = models.JSONField(default=list, blank=True)
    footer_links = models.JSONField(default=list, blank=True)
    seo_title = models.CharField(max_length=120, blank=True)
    seo_description = models.CharField(max_length=240, blank=True)
    editable_fields = {"header_links", "footer_links", "seo_title", "seo_description"}

    @property
    def brand_id(self):
        return self.branch.brand_id

    def __str__(self):
        return f"{self.branch.brand} · {self.branch.page.locale.language_code} settings"

    def clean(self):
        super().clean()
        for field in ("header_links", "footer_links"):
            try:
                validate_page_links(
                    getattr(self, field), brand=self.brand_id, locale=self.branch.page.locale_id,
                )
            except ValidationError as error:
                raise ValidationError({field: error.messages}) from error


class ReviewEvent(models.Model):
    class Action(models.TextChoices):
        DRAFTED = "drafted", "Draft saved"
        SUBMITTED = "submitted", "Submitted for review"
        RETURNED = "returned", "Returned to draft"
        SUPERSEDED = "superseded", "Replaced with a new draft"
        PUBLISHED = "published", "Published"
        RESTORED = "restored", "Revision restored to draft"
        UNPUBLISHED = "unpublished", "Unpublished"
        DELETED = "deleted", "Permanently deleted"

    brand = models.ForeignKey("brands.Brand", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    revision = models.ForeignKey("wagtailcore.Revision", on_delete=models.SET_NULL, null=True)
    record_type = models.ForeignKey("contenttypes.ContentType", on_delete=models.PROTECT)
    record_id = models.PositiveBigIntegerField()
    action = models.CharField(max_length=16, choices=Action.choices)
    timestamp = models.DateTimeField(auto_now_add=True)
    feedback = models.TextField(blank=True)

    class Meta:
        indexes = [models.Index(fields=["record_type", "record_id", "-id"], name="review_record_history")]


class MediaAsset(models.Model):
    class Kind(models.TextChoices):
        IMAGE = "image", "Image"
        VIDEO = "video", "Video"
        CAPTIONS = "captions", "Caption track"

    brand = models.ForeignKey("brands.Brand", on_delete=models.PROTECT)
    title = models.CharField(max_length=180)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    content_type = models.CharField(max_length=32)
    original = models.FileField(storage=private_media_storage, upload_to=media_upload_path)
    rendition = models.FileField(storage=private_media_storage, upload_to=media_upload_path, blank=True)
    width = models.PositiveIntegerField(null=True)
    height = models.PositiveIntegerField(null=True)
    rendition_width = models.PositiveIntegerField(null=True)
    rendition_height = models.PositiveIntegerField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class PendingMediaDeletion(models.Model):
    original = models.CharField(max_length=100)
    rendition = models.CharField(max_length=100, blank=True)


class Demo(PublicSettings):
    class Origin(models.TextChoices):
        SAMPLE = "sample", "Demonstration"
        CLIENT = "client", "Client work"

    branch = models.ForeignKey("brands.LocaleBranch", on_delete=models.PROTECT, editable=False)
    title = models.CharField(max_length=180)
    caption = models.CharField(max_length=220, blank=True)
    description = models.TextField(blank=True)
    origin = models.CharField(max_length=8, choices=Origin.choices, default=Origin.SAMPLE)
    approval_reference = models.CharField(max_length=220, blank=True)
    media_items = models.JSONField(default=list, blank=True)
    editable_fields = {"title", "caption", "description", "origin", "approval_reference", "media_items"}

    @property
    def brand_id(self):
        return self.branch.brand_id

    @property
    def locale_code(self):
        return self.branch.page.locale.language_code

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        from .media import validate_demo_media

        validate_demo_media(self, publishing=False)

    def validate_publication(self):
        from .media import validate_demo_media

        validate_demo_media(self, publishing=True)


class PathAlias(models.Model):
    brand = models.ForeignKey("brands.Brand", on_delete=models.PROTECT)
    locale = models.ForeignKey("wagtailcore.Locale", on_delete=models.PROTECT)
    page = models.ForeignKey(ContentPage, on_delete=models.PROTECT, related_name="route_aliases")
    path = models.CharField(max_length=2000)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["brand", "locale", "path"], name="one_alias_per_brand_locale")
        ]


class PreviewGrant(models.Model):
    digest = models.CharField(max_length=64, primary_key=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    page = models.ForeignKey(ContentPage, on_delete=models.CASCADE)
    revision = models.ForeignKey("wagtailcore.Revision", on_delete=models.CASCADE, related_name="+")
    page_revision = models.ForeignKey("wagtailcore.Revision", on_delete=models.CASCADE, related_name="+")
    demo_revisions = models.JSONField(default=dict)
    expires_at = models.DateTimeField(db_index=True)
