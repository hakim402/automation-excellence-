from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from wagtail.admin.auth import require_admin_access
from workspace.access import workspace_access
from workspace.context import workspace_context
from workspace.metrics import content_metrics, inquiry_metrics, publishing_activity


@never_cache
@require_admin_access
@workspace_access
def home(request):
    context = workspace_context(request)
    brand = context["workspace_brand"]
    if context["can_edit_content"]:
        context["dashboard_content"] = content_metrics(brand)
        context["dashboard_publishing"] = publishing_activity(brand)
    if context["can_read_inquiries"]:
        context["dashboard_inquiries"] = inquiry_metrics(brand, interval=request.GET.get("period", "week"))
    return render(request, "workspace/dashboard/index.html", context)


@never_cache
@require_safe
def dashboard_records(request, listing):
    if listing == "pending":
        listing = "drafts"
    headings = {"drafts": "Unpublished changes", "missing": "Missing translations", "live": "Published pages"}
    context = workspace_context(request)
    if not context["can_edit_content"] or listing not in headings:
        raise PermissionDenied
    return render(request, "workspace/dashboard/records.html", {
        **context, "heading": headings[listing], "records": content_metrics(context["workspace_brand"])[listing],
        "show_record_type": listing == "drafts",
    })
