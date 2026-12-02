from django import forms
from draftjs_exporter.error import ExporterException
from wagtail.admin.rich_text.editors.draftail import DraftailRichTextArea

_INVALID_BODY = object()


class WorkspaceDraftail(DraftailRichTextArea):
    def value_from_datadict(self, data, files, name):
        try:
            return super().value_from_datadict(data, files, name)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, ExporterException):
            return _INVALID_BODY

    def format_value(self, value):
        return super().format_value("" if value is _INVALID_BODY else value)


class WorkspaceBodyField(forms.CharField):
    def to_python(self, value):
        if value is _INVALID_BODY:
            raise forms.ValidationError("The page text could not be read. Please enter it again.")
        return super().to_python(value)
