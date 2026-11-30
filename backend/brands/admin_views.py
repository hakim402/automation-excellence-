from functools import wraps

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from django.views.decorators.cache import never_cache
from wagtail.admin import messages
from wagtail.admin.auth import require_admin_access

from .dashboard import content_metrics, inquiry_metrics, scoped_brands
from .forms import StaffForm
from .list_ui import choice_filter
from .models import Brand, Role
from .permissions import EDITOR_ROLES, can_edit, is_owner, require_owner, roles_by_brand
from .registry import LANGUAGES, SITES
from .settings_ui import settings_tabs
from .staff import save_staff


def workspace_access(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except PermissionDenied:
            return HttpResponseForbidden("You do not have access to this workspace action.")

    return wrapped


EDITOR_SECTIONS = ("pages", "services", "demos", "media", "cases")


def workspace_context(request):
    roles = roles_by_brand(request.user)
    if not roles:
        raise PermissionDenied
    options = [{"code": code, "name": site.name} for code, site in SITES.items() if code in roles]
    if len(options) > 1:
        options.insert(0, {"code": "all", "name": "All brands"})
    permitted = {option["code"] for option in options}
    active = request.session.get("active_brand")
    if active not in permitted:
        active = options[0]["code"]
    active_roles = [assignments for code, assignments in roles.items() if active in ("all", code)]
    return {
        "workspace_brand": active,
        "workspace_brand_name": next(option["name"] for option in options if option["code"] == active),
        "brand_options": options,
        "active_brand": active,
        "is_owner": is_owner(request.user),
        "staff_section_label": "Users & Access",
        "workspace_roles": roles,
        "can_edit_content": any(EDITOR_ROLES & value for value in active_roles),
        "can_read_inquiries": any(Role.INQUIRY_MANAGER in value for value in active_roles),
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
    return render(request, "workspace/switch_workspace.html", {
        **context, "heading": heading, "workspace_section": section,
        "destinations": [option for option in context["brand_options"] if option["code"] in permitted],
    }, status=403)


@never_cache
@require_admin_access
@workspace_access
def home(request):
    context = workspace_context(request)
    active = context["active_brand"]
    context["sites"] = [
        {"code": code, "name": SITES[code].name, "roles": [Role(role).label for role in sorted(roles)]}
        for code, roles in context["workspace_roles"].items()
        if active in ("all", code)
    ]
    content_codes = scoped_brands(context, EDITOR_ROLES)
    inquiry_codes = scoped_brands(context, {Role.INQUIRY_MANAGER})
    if content_codes:
        context["dashboard_content"] = content_metrics(content_codes)
        context["editable_sites"] = [option for option in context["brand_options"] if option["code"] in content_codes]
    if inquiry_codes:
        context["dashboard_inquiries"] = inquiry_metrics(inquiry_codes)
    return render(request, "workspace/home.html", context)


@never_cache
@require_safe
def dashboard_records(request, listing):
    headings = {"pending": "Revisions awaiting review", "missing": "Missing translations",
                "live": "Live pages"}
    context = workspace_context(request)
    codes = scoped_brands(context, EDITOR_ROLES)
    if not codes or listing not in headings:
        raise PermissionDenied
    return render(request, "workspace/dashboard_records.html", {
        **context, "heading": headings[listing], "records": content_metrics(codes)[listing],
    })


@never_cache
@require_POST
def select_brand(request):
    context = workspace_context(request)
    selected = request.POST.get("brand")
    if selected not in {option["code"] for option in context["brand_options"]}:
        raise PermissionDenied
    request.session["active_brand"] = selected
    section = request.POST.get("section")
    assignments = context["workspace_roles"]
    selected_roles = set().union(*assignments.values()) if selected == "all" else assignments[selected]
    if section in EDITOR_SECTIONS and EDITOR_ROLES & selected_roles:
        return redirect("workspace_records", listing=section)
    if section == "inquiries" and Role.INQUIRY_MANAGER in selected_roles:
        return redirect("workspace_inbox")
    return redirect("workspace_home")


@never_cache
def brand_details(request, code):
    context = workspace_context(request)
    if code not in context["workspace_roles"]:
        raise PermissionDenied
    brand = get_object_or_404(Brand.objects.select_related("site"), pk=code)
    editable = can_edit(request.user, code)
    from content.models import BrandSettings

    published = BrandSettings.objects.filter(brand=brand, live=True).first()
    return render(request, "workspace/brand.html", {
        **context, "brand": brand, "active_brand": code, "can_edit_brand": editable, "published": published,
        "settings_tabs": settings_tabs(code, can_edit=editable, owner=context["is_owner"]),
        "languages": [(locale, LANGUAGES[locale]) for locale in brand.definition.locales],
        "default_language": LANGUAGES[brand.definition.default_locale],
    })


@never_cache
def staff_list(request):
    require_owner(request.user)
    context = workspace_context(request)
    search = request.GET.get("q", "").strip()[:100]
    role = request.GET.get("role", "")
    statuses = {"active": "Active", "inactive": "Inactive"}
    status = request.GET.get("status", "")
    if status not in statuses:
        status = ""
    accounts = get_user_model().objects.prefetch_related("brand_assignments__brand").order_by("email", "username")
    if role == "owner":
        accounts = accounts.filter(is_superuser=True)
    elif role in Role.values:
        accounts = accounts.filter(brand_assignments__role=role).distinct()
    if status:
        accounts = accounts.filter(is_active=status == "active")
    if search:
        accounts = accounts.filter(Q(email__icontains=search) | Q(username__icontains=search) |
                                   Q(first_name__icontains=search) | Q(last_name__icontains=search))
    page = Paginator(accounts, 30).get_page(request.GET.get("page"))
    rows = []
    for account in page:
        if account.is_superuser:
            roles, brands = "Owner", "Automex and Infinity"
        else:
            assignments = list(account.brand_assignments.all())
            roles = ", ".join(dict.fromkeys(assignment.get_role_display() for assignment in assignments)) or "—"
            brands = ", ".join(dict.fromkeys(str(assignment.brand) for assignment in assignments)) or "No workspace roles"
        rows.append({"title": account.get_full_name() or account.username, "note": account.email,
                     "url": reverse("workspace_staff_edit", args=[account.pk]) if not account.is_superuser else "",
                     "cells": [{"text": roles}, {"text": brands}, {"status": "Active" if account.is_active else "Inactive"}]})
    filters = [choice_filter("role", "Role", [("owner", "Owner"), *Role.choices], role, "All roles")]
    return render(request, "workspace/staff_list.html", {
        **context, "rows": rows, "page_obj": page, "heading": context["staff_section_label"], "primary_column": "User",
        "columns": ("Role", "Brands", "Status"), "search": search, "search_label": "Search users",
        "list_url": reverse("workspace_staff_list"), "filter_controls": filters,
        "tabs": [("", "All users"), *statuses.items()], "tab_active": status,
        "hidden_filters": [("status", status)] if status else [],
        "filters_active": bool(search or role or status),
    })


@never_cache
@require_http_methods(["GET", "POST"])
def staff_edit(request, account_id=None):
    require_owner(request.user)
    account = None
    initial = {"is_active": True}
    if account_id is not None:
        account = get_object_or_404(get_user_model(), pk=account_id, is_superuser=False)
        initial.update({
            field: getattr(account, field) for field in ("first_name", "last_name", "email", "is_active")
        })
        for code in SITES:
            initial[f"roles_{code}"] = list(account.brand_assignments.filter(
                brand_id=code
            ).values_list("role", flat=True))
    form = StaffForm(request.POST if request.method == "POST" else None, account=account, initial=initial, label_suffix="")
    if request.method == "POST" and form.is_valid():
        try:
            save_staff(actor=request.user, account=account, data=form.cleaned_data, assignments=form.assignments())
        except IntegrityError:
            form.add_error(None, "The account could not be saved. Check its email and reload the form.")
        else:
            messages.success(request, "Staff account saved.")
            return redirect("workspace_staff_list")
    return render(request, "workspace/staff_edit.html", {
        **workspace_context(request), "form": form, "account": account,
        "workspace_nav_route": "workspace_staff_list", "return_url": reverse("workspace_staff_list"),
    })
