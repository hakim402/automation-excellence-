from django import forms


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
