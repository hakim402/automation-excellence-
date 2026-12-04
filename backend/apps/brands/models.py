from django.conf import settings
from django.db import models

from .registry import SITES


class Brand(models.Model):
    code = models.SlugField(
        primary_key=True, max_length=24, choices=[(code, site.name) for code, site in SITES.items()]
    )
    site = models.OneToOneField("wagtailcore.Site", on_delete=models.PROTECT)

    @property
    def definition(self):
        return SITES[self.code]

    def __str__(self):
        return self.definition.name


class LocaleBranch(models.Model):
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="branches")
    page = models.OneToOneField("wagtailcore.Page", on_delete=models.PROTECT)

    class Meta:
        ordering = ("brand_id", "page__locale__language_code")


class Role(models.TextChoices):
    EDITOR = "editor", "Editor"
    PUBLISHER = "publisher", "Publisher"
    INQUIRY_MANAGER = "inquiry_manager", "Inquiry Manager"


class StaffAssignment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="brand_assignments")
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT)
    role = models.CharField(max_length=24, choices=Role.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("user", "brand", "role"), name="one_staff_role_per_brand"),
            models.CheckConstraint(condition=models.Q(role__in=Role.values), name="known_staff_role"),
        ]


class AccessEvent(models.Model):
    timestamp = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    account = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    action = models.CharField(max_length=24)
    changes = models.JSONField()


class NotificationRecipient(models.Model):
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name="notification_recipients")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("brand", "user"), name="one_notification_recipient_per_brand")
        ]


class AdminLoginAttempt(models.Model):
    key = models.CharField(primary_key=True, max_length=64)
    window_ends_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveIntegerField(default=0)
    retry_at = models.DateTimeField(null=True)
