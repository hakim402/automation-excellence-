from apps.brands.models import Role
from apps.brands.permissions import can_manage_inquiries, eligible_inquiry_users, require_owner
from apps.brands.registry import LANGUAGES, SITES
from apps.content.catalog import ServiceKey
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.core.validators import validate_email
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from apps.inquiries.admin_ui.forms import AssignmentForm, NoteForm, ReplyForm
from apps.inquiries.models import Inquiry, InquiryEvent, NotificationJob
from apps.inquiries.replies import prepare_reply, read_reply, reply_identity, send_reply
from apps.inquiries.workflow import add_note, delete_inquiry, requeue, update_inquiry
from wagtail.admin import messages
from workspace.context import listing_brand, workspace_context, workspace_section_unavailable
from workspace.lists import choice_filter


def permitted_inquiry_brands(context):
    return [code for code, roles in context["workspace_roles"].items() if Role.INQUIRY_MANAGER in roles]


def inbox_filters(request):
    return {key: request.GET[key] for key in (
        "brand", "service", "status", "q", "assignee", "sort", "unassigned", "review", "delivery", "page",
    ) if key in request.GET}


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
    failed_only = request.GET.get("delivery") == "1"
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
    if unassigned:
        assignee = "unassigned"
    if assignee == "unassigned":
        query = query.filter(assignee__isnull=True)
    elif assignee in available:
        query = query.filter(assignee_id=assignee)
    elif assignee:
        query = query.none()
    if retention:
        query = query.filter(retention_review=True)
    if failed_only:
        query = query.filter(notification__status=NotificationJob.Status.FAILED)
    if search:
        query = query.filter(Q(name__icontains=search) | Q(company__icontains=search) | Q(email__icontains=search))
    page = Paginator(query.order_by("created_at" if order == "oldest" else "-created_at", "pk"), 40).get_page(request.GET.get("page"))
    rows = []
    for item in page:
        failed = getattr(item, "notification", None) and item.notification.status == NotificationJob.Status.FAILED
        note = " · ".join(label for label, present in (("Delivery failed", failed), ("Retention review", context["is_owner"] and item.retention_review)) if present)
        rows.append({
            "item": item, "language": LANGUAGES[item.locale], "note": note,
            "url": reverse("workspace_inquiry_detail", args=[item.pk], query=inbox_filters(request)),
        })
    choices = [("all", "All brands")] if len(permitted) > 1 else []
    choices.extend((code, SITES[code].name) for code in permitted)
    filters = [choice_filter("brand", "Brand", choices, brand),
               choice_filter("service", "Service", ServiceKey.choices, service, "All services"),
               choice_filter("assignee", "Assignee", [("unassigned", "Unassigned"), *sorted(available.items(), key=lambda item: item[1].casefold())], assignee, "All assignees"),
               choice_filter("sort", "Sort", [("newest", "Newest first"), ("oldest", "Oldest first")], order)]
    checks = [("delivery", "Delivery failed", failed_only)]
    if context["is_owner"]:
        checks.append(("review", "Retention review", retention))
    return render(request, "workspace/inquiries/inbox.html", {
        **context, "active_brand": brand, "rows": rows, "page_obj": page, "heading": "Inquiries",
        "tabs": [("", "All inquiries"), *Inquiry.Status.choices], "tab_active": status,
        "filter_controls": filters, "hidden_filters": [("status", status)], "checkbox_filters": checks,
        "search": search, "search_label": "Search name, company, or email", "list_url": reverse("workspace_inbox"),
        "clear_url": reverse("workspace_inbox", query={"brand": brand}),
        "filters_active": bool(search or service or status or unassigned or assignee or retention or failed_only),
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
    filters = inbox_filters(request)
    detail_url = reverse("workspace_inquiry_detail", args=[pk], query=filters)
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
            return redirect(detail_url)
    elif action == "note" and note.is_valid():
        try:
            add_note(request.user, pk, note.cleaned_data["note"])
        except ValidationError as error:
            note.add_error(None, error)
        else:
            messages.success(request, "Internal note added.")
            return redirect(detail_url)
    elif action == "retry":
        try:
            requeue(request.user, pk)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, "Notification requeued.")
        return redirect(detail_url)

    activities = [{
        "event": event,
        "status": dict(Inquiry.Status.choices).get(event.change.get("after")) if event.action == InquiryEvent.Action.STATUS else None,
    } for event in inquiry.events.select_related("actor").order_by("-recorded_at", "-pk")]
    job = getattr(inquiry, "notification", None)
    reasons = {"no_recipients": "No eligible notification recipients", "smtp_unavailable": "Email delivery failed"}
    phone_number = "".join(char for char in (inquiry.phone or "") if char.isascii() and char.isdecimal())
    if phone_number and (inquiry.phone or "").lstrip().startswith("+"):
        phone_number = "+" + phone_number
    return render(request, "workspace/inquiries/detail.html", {
        **context, "active_brand": inquiry.brand_id, "inquiry": inquiry, "job": job,
        "assignment": assignment, "note_form": note, "activity": activities,
        "reply_url": reverse("workspace_inquiry_reply", args=[pk], query=filters),
        "reply_available": bool(reply_identity(inquiry.brand_id)),
        "language": LANGUAGES[inquiry.locale], "delivery_reason": reasons.get(job.failure, "") if job else "",
        "notes": inquiry.notes.select_related("actor").order_by("-created_at", "-pk"),
        "workspace_nav_route": "workspace_inbox", "phone_number": phone_number,
        "return_url": reverse("workspace_inbox", query=filters or {"brand": inquiry.brand_id}),
    })


@never_cache
@require_http_methods(["GET", "POST"])
def reply(request, pk):
    inquiry = fetch_inquiry(request, pk)
    back = reverse("workspace_inquiry_detail", args=[pk], query=inbox_filters(request))
    identity = reply_identity(inquiry.brand_id)
    if not identity:
        messages.error(request, "Admin email replies are unavailable for this brand.")
        return redirect(back)

    initial = {"subject": f"Re: Your inquiry to {inquiry.brand}"}
    data = request.POST if request.method == "POST" else None
    intent = data.get("intent") if data is not None else ""
    form = ReplyForm(data if intent == "preview" else None, initial=initial, label_suffix="")
    preview = None
    token = ""
    reply_error = ""
    try:
        if intent == "preview" and form.is_valid():
            validate_email(inquiry.email)
            token = prepare_reply(inquiry, request.user, identity, form.cleaned_data)
            preview = form.cleaned_data
        elif intent in ("send", "edit"):
            reviewed = read_reply(data.get("token", ""), inquiry, request.user, identity)
            if intent == "edit":
                form = ReplyForm(initial=reviewed, label_suffix="")
            else:
                outcome = send_reply(request.user, pk, reviewed)
                if outcome == "accepted":
                    messages.success(request, "The mail server accepted your reply. It is recorded in the inquiry history.")
                elif outcome == "failed":
                    messages.error(request, "The reply could not be sent. Check its history before composing another reply.")
                elif outcome == "unconfirmed":
                    messages.warning(request, "Mail server acceptance could not be confirmed. Check the brand mailbox before sending again.")
                else:
                    messages.info(request, "This reply was already submitted. Check the inquiry history for its result.")
                return redirect(back)
    except ValidationError as error:
        reply_error = " ".join(error.messages)
    except Inquiry.DoesNotExist as error:
        raise Http404("Inquiry no longer exists.") from error

    return render(request, "workspace/inquiries/reply.html", {
        **workspace_context(request), "inquiry": inquiry, "active_brand": inquiry.brand_id,
        "workspace_nav_route": "workspace_inbox", "form": form, "preview": preview,
        "token": token, "reply_error": reply_error, "sender": identity[0], "reply_to": identity[1], "back": back,
    })


@never_cache
@require_http_methods(["GET", "POST"])
def remove(request, pk):
    require_owner(request.user)
    inquiry = fetch_inquiry(request, pk)
    filters = inbox_filters(request)
    if request.method == "POST":
        delete_inquiry(request.user, pk)
        messages.success(request, "Inquiry deleted.")
        return redirect(reverse("workspace_inbox", query=filters or {"brand": inquiry.brand_id}))
    return render(request, "workspace/inquiries/delete.html", {
        **workspace_context(request), "inquiry": inquiry, "active_brand": inquiry.brand_id,
        "back": reverse("workspace_inquiry_detail", args=[pk], query=filters), "workspace_nav_route": "workspace_inbox",
    })
