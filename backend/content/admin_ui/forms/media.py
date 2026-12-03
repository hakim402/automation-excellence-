from django import forms


class MediaTitleForm(forms.Form):
    title = forms.CharField(max_length=180)


class UploadForm(MediaTitleForm):
    file = forms.FileField(help_text="JPEG, PNG, WebP, MP4, or WebVTT")
