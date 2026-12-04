from apps.brands.permissions import eligible_inquiry_users
from django import forms
from django.contrib.auth import get_user_model
from apps.inquiries.models import Inquiry


class AssignmentForm(forms.Form):
    assignee = forms.ModelChoiceField(label="Assigned to", queryset=get_user_model().objects.none(), required=False, empty_label="Unassigned")
    status = forms.ChoiceField(choices=Inquiry.Status.choices)

    def __init__(self, *args, inquiry, **kwargs):
        super().__init__(*args, label_suffix="", initial={"status": inquiry.status, "assignee": inquiry.assignee_id}, **kwargs)
        users = eligible_inquiry_users(inquiry.brand_id).order_by("first_name", "last_name", "username")
        self.fields["assignee"].queryset = users
        self.fields["assignee"].label_from_instance = lambda user: user.get_full_name() or user.username


class NoteForm(forms.Form):
    note = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={"rows": 3, "dir": "auto"}))


class ReplyForm(forms.Form):
    subject = forms.CharField(max_length=180, widget=forms.TextInput(attrs={"dir": "auto", "autofocus": True}))
    body = forms.CharField(label="Message", max_length=10_000, widget=forms.Textarea(attrs={"rows": 8, "dir": "auto"}))

    def clean_subject(self):
        subject = self.cleaned_data["subject"]
        if any(char in subject for char in "\r\n"):
            raise forms.ValidationError("Enter a single-line subject.")
        return subject
