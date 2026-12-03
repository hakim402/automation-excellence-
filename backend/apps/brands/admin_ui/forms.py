from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from apps.brands.models import Role
from apps.brands.registry import SITES


class StaffForm(forms.Form):
    first_name = forms.CharField(label="First name", max_length=150)
    last_name = forms.CharField(label="Last name", max_length=150, required=False)
    email = forms.EmailField(max_length=150)
    is_active = forms.BooleanField(required=False, label="Active")
    temporary_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}), required=False
    )

    def __init__(self, *args, account=None, **kwargs):
        self.account = account
        super().__init__(*args, **kwargs)
        self.fields["temporary_password"].required = account is None
        if account:
            self.fields["temporary_password"].help_text = "Enter a password only to replace the current one."
        for code, brand in SITES.items():
            self.fields[f"roles_{code}"] = forms.MultipleChoiceField(
                label=f"{brand.name} roles",
                required=False,
                choices=Role.choices,
                widget=forms.CheckboxSelectMultiple,
            )

    def clean_email(self):
        address = self.cleaned_data["email"].lower()
        users = get_user_model().objects.filter(username__iexact=address)
        if self.account:
            users = users.exclude(pk=self.account.pk)
        if users.exists():
            raise forms.ValidationError("An account already uses this email address.")
        return address

    def clean(self):
        values = super().clean()
        password = values.get("temporary_password")
        if password:
            profile = get_user_model()(
                username=values.get("email", ""),
                email=values.get("email", ""),
                first_name=values.get("first_name", ""),
                last_name=values.get("last_name", ""),
            )
            try:
                validate_password(password, user=profile)
            except forms.ValidationError as error:
                self.add_error("temporary_password", error)
        return values

    def assignments(self):
        return {
            (code, role) for code in SITES for role in self.cleaned_data[f"roles_{code}"]
        }
