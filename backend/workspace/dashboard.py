from apps.brands.models import Role
from apps.brands.permissions import EDITOR_ROLES
from apps.brands.registry import SITES
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from wagtail.admin.auth import require_admin_access
from workspace.access import workspace_access
from workspace.context import workspace_context
from workspace.metrics import content_metrics, inquiry_metrics, scoped_brands


@never_cache
@require_admin_access
@workspace_access
def home(request):
    context = workspace_context(request)
    active = context["active_brand"]
    context["sites"] = [{
        "code": active, "name": SITES[active].name,
        "roles": [Role(role).label for role in sorted(context["workspace_roles"][active])],
    }]
    content_codes = scoped_brands(context, EDITOR_ROLES)
    inquiry_codes = scoped_brands(context, {Role.INQUIRY_MANAGER})
    if content_codes:
        context["dashboard_content"] = content_metrics(content_codes)
        context["editable_sites"] = [option for option in context["brand_options"] if option["code"] in content_codes]
    if inquiry_codes:
        context["dashboard_inquiries"] = inquiry_metrics(inquiry_codes)
    return render(request, "workspace/dashboard/index.html", context)


@never_cache
@require_safe
def dashboard_records(request, listing):
    if listing == "pending":
        listing = "drafts"
    headings = {"drafts": "Drafts", "missing": "Missing translations",
                "live": "Live pages"}
    context = workspace_context(request)
    codes = scoped_brands(context, EDITOR_ROLES)
    if not codes or listing not in headings:
        raise PermissionDenied
    return render(request, "workspace/dashboard/records.html", {
        **context, "heading": headings[listing], "records": content_metrics(codes)[listing],
    })
