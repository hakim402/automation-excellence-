from apps.brands.models import Role
from apps.brands.permissions import EDITOR_ROLES, is_owner, roles_by_brand
from apps.brands.registry import SITES
from django.core.exceptions import PermissionDenied
from django.shortcuts import render


def workspace_context(request):
    roles = roles_by_brand(request.user)
    if not roles:
        raise PermissionDenied
    options = [{"code": code, "name": site.name} for code, site in SITES.items() if code in roles]
    active = request.session.get("active_brand")
    if active not in roles:
        active = "automex" if "automex" in roles else options[0]["code"]
        request.session["active_brand"] = active
    active_roles = roles[active]
    return {
        "workspace_brand": active,
        "workspace_brand_name": SITES[active].name,
        "brand_options": options,
        "active_brand": active,
        "is_owner": is_owner(request.user),
        "staff_section_label": "Users & Access",
        "workspace_roles": roles,
        "can_edit_content": bool(EDITOR_ROLES & active_roles),
        "can_read_inquiries": Role.INQUIRY_MANAGER in active_roles,
    }


def listing_brand(request, context, permitted):
    if not permitted:
        raise PermissionDenied
    selected = request.GET.get("brand", context["workspace_brand"])
    if selected == "all" or selected in permitted:
        return selected
    if "brand" in request.GET:
        raise PermissionDenied
    return None


def workspace_section_unavailable(request, context, permitted, section, heading):
    return render(request, "workspace/brands/switch.html", {
        **context, "heading": heading, "workspace_section": section,
        "destinations": [option for option in context["brand_options"] if option["code"] in permitted],
    }, status=403)
