from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from wagtail.admin import messages

from brands.admin_views import listing_brand, workspace_context, workspace_section_unavailable
from brands.list_ui import choice_filter
from brands.models import Role
from brands.permissions import can_manage_inquiries, eligible_inquiry_users, require_owner
from brands.registry import LANGUAGES, SITES
from content.catalog import ServiceKey

from .models import Inquiry, InquiryEvent, NotificationJob
from .workflow import add_note, delete_inquiry, requeue, update_inquiry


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


def permitted_inquiry_brands(context):
    return [code for code, roles in context["workspace_roles"].items() if Role.INQUIRY_MANAGER in roles]


@never_cache
@require_safe
def inbox(request):
    context = workspace_context(request)
    permitted = permitted_inquiry_brands(context)
    brand = listing_brand(request, context, permitted)
    context["workspace_section"] = "inquiries"
    if brand is None:
        return workspace_section_unavailable(request, context, permitted, "inquiries", "Inquiries")
    service = request.GET.get("service", "")
    status = request.GET.get("status", "")
    search = request.GET.get("q", "").strip()[:100]
    unassigned = request.GET.get("unassigned") == "1"
    retention = request.GET.get("review") == "1"
    if retention and not context["is_owner"]:
        raise PermissionDenied
    selected = permitted if brand == "all" else [brand]
    available = {str(user.pk): user.get_full_name() or user.username
                 for code in selected for user in eligible_inquiry_users(code)}
    assignee = request.GET.get("assignee", "")
    order = request.GET.get("sort", "newest")
    query = Inquiry.objects.filter(brand_id__in=selected).select_related("brand", "assignee", "notification")
    if service in ServiceKey.values:
        query = query.filter(service_key=service)
    if status in Inquiry.Status.values:
        query = query.filter(status=status)
    if unassigned or assignee == "unassigned":
        query = query.filter(assignee__isnull=True)
    elif assignee in available:
        query = query.filter(assignee_id=assignee)
    elif assignee:
        query = query.none()
    if retention:
        query = query.filter(retention_review=True)
    if search:
        query = query.filter(Q(name__icontains=search) | Q(company__icontains=search))
    page = Paginator(query.order_by("created_at" if order == "oldest" else "-created_at", "pk"), 40).get_page(request.GET.get("page"))
    rows = []
    for item in page:
        failed = getattr(item, "notification", None) and item.notification.status == NotificationJob.Status.FAILED
        note = " · ".join(label for label, present in (("Delivery failed", failed), ("Retention review", context["is_owner"] and item.retention_review)) if present)
        cells = [{"brand": str(item.brand), "code": item.brand_id}, {"text": item.get_service_key_display() or "—"},
                 {"text": LANGUAGES[item.locale]}, {"text": (item.assignee.get_full_name() or item.assignee.username) if item.assignee else "Unassigned"},
                 {"status": item.get_status_display(), "note": note}]
        rows.append({"title": item.name, "note": item.company, "cells": cells, "action": "Open",
                     "url": reverse("workspace_inquiry_detail", args=[item.pk])})
    choices = [("all", "All brands")] if len(permitted) > 1 else []
    choices.extend((code, SITES[code].name) for code in permitted)
    filters = [choice_filter("brand", "Brand", choices, brand),
               choice_filter("service", "Service", ServiceKey.choices, service, "All services"),
               choice_filter("assignee", "Assignee", [("unassigned", "Unassigned"), *sorted(available.items(), key=lambda item: item[1].casefold())], assignee, "All assignees"),
               choice_filter("sort", "Sort", [("newest", "Newest first"), ("oldest", "Oldest first")], order)]
    checks = [("unassigned", "Unassigned only", unassigned)]
    if context["is_owner"]:
        checks.append(("review", "Retention review", retention))
    return render(request, "workspace/inbox.html", {
        **context, "active_brand": brand, "rows": rows, "page_obj": page, "heading": "Inquiries",
        "columns": ("Brand", "Service", "Language", "Assignee", "Status"), "primary_column": "Request",
        "tabs": [("", "All inquiries"), *Inquiry.Status.choices], "tab_active": status,
        "filter_controls": filters, "hidden_filters": [("status", status)], "checkbox_filters": checks,
        "search": search, "search_label": "Search inquiries", "list_url": reverse("workspace_inbox"),
        "clear_url": reverse("workspace_inbox", query={"brand": brand}),
        "filters_active": bool(search or service or status or unassigned or assignee or retention),
    })


def fetch_inquiry(request, pk):
    inquiry = get_object_or_404(Inquiry.objects.select_related("brand", "assignee", "notification"), pk=pk)
    if not can_manage_inquiries(request.user, inquiry.brand_id):
        raise PermissionDenied
    return inquiry


@never_cache
@require_http_methods(["GET", "POST"])
def detail(request, pk):
    inquiry = fetch_inquiry(request, pk)
    context = workspace_context(request)
    data = request.POST if request.method == "POST" else None
    action = data.get("action") if data is not None else None
    assignment = AssignmentForm(data if action == "update" else None, inquiry=inquiry)
    note = NoteForm(data if action == "note" else None, label_suffix="")
    if action == "update" and assignment.is_valid():
        try:
            update_inquiry(request.user, pk, **assignment.cleaned_data)
        except ValidationError as error:
            assignment.add_error(None, error)
        else:
            messages.success(request, "Inquiry updated.")
            return redirect("workspace_inquiry_detail", pk=pk)
    elif action == "note" and note.is_valid():
        try:
            add_note(request.user, pk, note.cleaned_data["note"])
        except ValidationError as error:
            note.add_error(None, error)
        else:
            messages.success(request, "Internal note added.")
            return redirect("workspace_inquiry_detail", pk=pk)
    elif action == "retry":
        try:
            requeue(request.user, pk)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, "Notification requeued.")
        return redirect("workspace_inquiry_detail", pk=pk)

    activities = [{
        "event": event,
        "status": dict(Inquiry.Status.choices).get(event.change.get("after")) if event.action == InquiryEvent.Action.STATUS else None,
    } for event in inquiry.events.select_related("actor").order_by("-recorded_at", "-pk")]
    job = getattr(inquiry, "notification", None)
    reasons = {"no_recipients": "No eligible notification recipients", "smtp_unavailable": "Email delivery failed"}
    return render(request, "workspace/inquiry_detail.html", {
        **context, "active_brand": inquiry.brand_id, "inquiry": inquiry, "job": job,
        "assignment": assignment, "note_form": note, "activity": activities,
        "language": LANGUAGES[inquiry.locale], "delivery_reason": reasons.get(job.failure, "") if job else "",
        "notes": inquiry.notes.select_related("actor").order_by("-created_at", "-pk"),
        "workspace_nav_route": "workspace_inbox", "return_url": reverse("workspace_inbox", query={"brand": inquiry.brand_id}),
    })


@never_cache
@require_http_methods(["GET", "POST"])
def remove(request, pk):
    require_owner(request.user)
    inquiry = fetch_inquiry(request, pk)
    if request.method == "POST":
        delete_inquiry(request.user, pk)
        messages.success(request, "Inquiry deleted.")
        return redirect("workspace_inbox")
    return render(request, "workspace/inquiry_delete.html", {
        **workspace_context(request), "inquiry": inquiry, "active_brand": inquiry.brand_id,
        "back": reverse("workspace_inquiry_detail", args=[pk]), "workspace_nav_route": "workspace_inbox",
    })
