from apps.brands.models import Role
from apps.brands.permissions import EDITOR_ROLES
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from workspace.context import workspace_context


EDITOR_SECTIONS = ("pages", "services", "demos", "media", "cases")


@never_cache
@require_POST
def select_brand(request):
    context = workspace_context(request)
    selected = request.POST.get("brand")
    if selected not in context["workspace_roles"]:
        raise PermissionDenied
    request.session["active_brand"] = selected
    section = request.POST.get("section")
    selected_roles = context["workspace_roles"][selected]
    if section in EDITOR_SECTIONS and EDITOR_ROLES & selected_roles:
        return redirect("workspace_records", listing=section)
    if section == "inquiries" and Role.INQUIRY_MANAGER in selected_roles:
        return redirect("workspace_inbox")
    return redirect("workspace_home")
