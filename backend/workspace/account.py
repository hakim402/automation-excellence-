from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe
from PIL import Image
from wagtail.admin.forms.account import AvatarPreferencesForm
from wagtail.admin.views.account import AccountView, AvatarSettingsPanel

from workspace.context import workspace_context


class WorkspaceAvatarForm(AvatarPreferencesForm):
    def clean_avatar(self):
        if self.cleaned_data["avatar"] is False:
            return False
        return super().clean_avatar()


class WorkspaceAccountView(AccountView):
    template_name = "workspace/account/profile.html"

    def dispatch(self, request, *args, **kwargs):
        self.workspace = workspace_context(request)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["panels_by_tab"] = {
            tab: [(panel, panel.get_form() if panel.form_class else None) for panel in panels]
            for tab, panels in context["panels_by_tab"].items()
        }
        return {**context, **self.workspace}

    def get_panels(self):
        panels = super().get_panels()
        for panel in panels:
            if type(panel) is AvatarSettingsPanel:
                panel.form_class = WorkspaceAvatarForm
        return panels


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
