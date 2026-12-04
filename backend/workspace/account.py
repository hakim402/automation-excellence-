from django.http import FileResponse, Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_safe
from PIL import Image
from wagtail.admin.forms.account import AvatarPreferencesForm
from wagtail.admin.views.account import (
    AccountView, AvatarSettingsPanel, ChangePasswordPanel, LocaleSettingsPanel,
    NotificationsSettingsPanel, SettingsTab, ThemeSettingsPanel,
)

from workspace.context import workspace_context


class WorkspaceAvatarForm(AvatarPreferencesForm):
    def clean_avatar(self):
        if self.cleaned_data["avatar"] is False:
            return False
        return super().clean_avatar()


PREFERENCES = SettingsTab("preferences", _("Preferences"), order=150)
SECURITY = SettingsTab("security", _("Security"), order=200)
NOTIFICATIONS = SettingsTab("notifications", _("Editorial notifications"), order=250)


def account_url(section):
    return reverse("wagtailadmin_account", query={"section": section} if section != "profile" else None)


class WorkspacePasswordPanel(ChangePasswordPanel):
    tab = SECURITY

    def get_form(self):
        if self.request.method == "POST" and self.request.POST.get("account_section") == self.tab.name:
            form = self.form_class(self.user, self.request.POST, prefix=self.name)
        else:
            form = super().get_form()
        for field in form.fields.values():
            field.required = True
        return form


class WorkspaceAccountView(AccountView):
    template_name = "workspace/account/profile.html"

    def dispatch(self, request, *args, **kwargs):
        self.workspace = workspace_context(request)
        return super().dispatch(request, *args, **kwargs)

    @cached_property
    def available_panels(self):
        panels = []
        for panel in super().get_panels():
            if type(panel) is AvatarSettingsPanel:
                panel.form_class = WorkspaceAvatarForm
            elif type(panel) in (LocaleSettingsPanel, ThemeSettingsPanel):
                panel.tab = PREFERENCES
            elif type(panel) is ChangePasswordPanel:
                panel = WorkspacePasswordPanel(panel.request, panel.user, panel.profile)
            elif type(panel) is NotificationsSettingsPanel:
                panel.tab = NOTIFICATIONS
            panels.append(panel)
        return panels

    @cached_property
    def sections(self):
        return {tab.name: (tab, panels) for tab, panels in self.get_panels_by_tab(self.available_panels).items()}

    @cached_property
    def selected_section(self):
        if self.request.method == "POST":
            return self.request.POST.get("account_section")
        section = self.request.GET.get("section")
        return section if section in self.sections else "profile"

    def get_panels(self):
        if self.selected_section is None:
            return self.available_panels
        return self.sections[self.selected_section][1]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        forms_by_section = {
            tab.name: [(panel, panel.get_form() if panel.form_class else None) for panel in panels]
            for tab, panels in context["panels_by_tab"].items()
        }
        section = self.selected_section
        if section is None:
            section = next((name for name, panels in forms_by_section.items()
                            if any(form is not None and form.errors for _, form in panels)), "profile")

        account_forms = forms_by_section[section]
        for panel, form in account_forms:
            if form is None:
                continue
            form.label_suffix = ""
            if panel.name == "name_email" and "email" in form.fields:
                form.fields["email"].label = _("Account email")
                form.fields["email"].help_text = _("Used for account emails and password recovery.")

        current_user = self.request.user
        sign_in = current_user.get_username()
        return {
            **context, **self.workspace,
            "account_sections": [(name, tab.title, account_url(name)) for name, (tab, _) in self.sections.items()],
            "account_section": section,
            "account_section_title": self.sections[section][0].title,
            "account_form_url": account_url(section),
            "account_forms": account_forms,
            "account_sign_in": sign_in if sign_in != current_user.email else "",
        }

    @method_decorator(sensitive_post_parameters())
    def post(self, request):
        section = self.selected_section
        if section is not None and section not in self.sections:
            raise Http404
        response = super().post(request)
        if response.status_code == 302 and section is not None:
            return redirect(account_url(section))
        return response


@never_cache
@require_safe
def account_avatar(request):
    workspace_context(request)
    profile = getattr(request.user, "wagtail_userprofile", None)
    if not profile or not profile.avatar:
        raise Http404
    try:
        photo = profile.avatar.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    try:
        with Image.open(photo) as image:
            content_type = Image.MIME.get(image.format, "application/octet-stream")
        photo.seek(0)
    except (OSError, Image.DecompressionBombError) as error:
        photo.close()
        raise Http404 from error
    response = FileResponse(photo, content_type=content_type)
    response["X-Content-Type-Options"] = "nosniff"
    return response
