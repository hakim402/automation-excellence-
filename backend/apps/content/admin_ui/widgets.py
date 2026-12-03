from apps.content.models import Demo, MediaAsset
from django import forms
from django.urls import reverse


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
