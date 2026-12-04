from apps.brands.admin_ui.forms import StaffForm
from apps.brands.models import AccessEvent, Role
from apps.brands.permissions import require_owner
from apps.brands.registry import SITES
from apps.brands.staff import save_staff
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q, Value
from django.db.models.functions import Concat
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from wagtail.admin import messages
from workspace.context import workspace_context
from workspace.lists import choice_filter


def directory_filters(request):
    return {key: request.GET[key] for key in ("q", "staff_brand", "role", "status", "page") if key in request.GET}


@never_cache
@require_safe
def staff_list(request):
    require_owner(request.user)
    context = workspace_context(request)
    search = request.GET.get("q", "").strip()[:100]
    role = request.GET.get("role", "")
    brand = request.GET.get("staff_brand", "")
    if brand not in SITES:
        brand = ""
    statuses = {"active": "Active", "inactive": "Inactive"}
    status = request.GET.get("status", "")
    if status not in statuses:
        status = ""
    accounts = get_user_model().objects.prefetch_related("brand_assignments__brand").order_by("email", "username")
    if role == "owner":
        accounts = accounts.filter(is_superuser=True)
    elif role in Role.values:
        assignments = Q(brand_assignments__role=role)
        if brand:
            assignments &= Q(brand_assignments__brand_id=brand)
        accounts = accounts.filter(assignments).distinct()
    elif brand:
        accounts = accounts.filter(Q(is_superuser=True) | Q(brand_assignments__brand_id=brand)).distinct()
    if status:
        accounts = accounts.filter(is_active=status == "active")
    if search:
        accounts = accounts.alias(full_name=Concat("first_name", Value(" "), "last_name"))
        for term in search.split():
            accounts = accounts.filter(Q(email__icontains=term) | Q(username__icontains=term) | Q(full_name__icontains=term))
    page = Paginator(accounts, 30).get_page(request.GET.get("page"))
    rows = []
    query = directory_filters(request)
    for account in page:
        assignments = {(assignment.brand_id, assignment.role) for assignment in account.brand_assignments.all()}
        access = []
        for code, site in SITES.items():
            labels = ["Owner"] if account.is_superuser else [
                label for value, label in Role.choices if (code, value) in assignments
            ]
            if labels:
                access.append({"code": code, "name": site.name, "roles": ", ".join(labels)})
        rows.append({
            "title": account.get_full_name() or account.username, "email": account.email, "access": access,
            "status": "Active" if account.is_active else "Inactive",
            "edit": reverse("workspace_staff_edit", args=[account.pk], query=query) if not account.is_superuser else "",
            "history": reverse("workspace_staff_history", args=[account.pk], query=query),
        })
    filters = [
        choice_filter("staff_brand", "Brand", [(code, site.name) for code, site in SITES.items()], brand, "All brands"),
        choice_filter("role", "Role", [("owner", "Owner"), *Role.choices], role, "All roles"),
    ]
    return render(request, "workspace/staff/list.html", {
        **context, "rows": rows, "page_obj": page, "heading": context["staff_section_label"],
        "search": search, "search_label": "Search name or email",
        "add_url": reverse("workspace_staff_add", query=query),
        "list_url": reverse("workspace_staff_list"), "filter_controls": filters,
        "tabs": [("", "All users"), *statuses.items()], "tab_active": status,
        "hidden_filters": [("status", status)] if status else [],
        "filters_active": bool(search or role or status or brand),
    })


@never_cache
@require_http_methods(["GET", "POST"])
def staff_edit(request, account_id=None):
    require_owner(request.user)
    return_url = reverse("workspace_staff_list", query=directory_filters(request))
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
            return redirect(return_url)
    return render(request, "workspace/staff/edit.html", {
        **workspace_context(request), "form": form, "account": account,
        "workspace_nav_route": "workspace_staff_list", "return_url": return_url,
        "role_fields": [
            (form[f"roles_{code}"], Role.INQUIRY_MANAGER in initial.get(f"roles_{code}", [])) for code in SITES
        ],
    })


@never_cache
@require_safe
def staff_history(request, account_id):
    require_owner(request.user)
    account = get_object_or_404(get_user_model(), pk=account_id)
    records = AccessEvent.objects.filter(account=account).select_related("actor").order_by("-timestamp", "-pk")
    page = Paginator(records, 10).get_page(request.GET.get("history_page"))
    roles = dict(Role.choices)

    def describe(assignments):
        return [f"{SITES[brand].name} · {roles[role]}" for brand, role in assignments
                if brand in SITES and role in roles]

    events = [{
        "record": event, "added": describe(event.changes.get("rolesAdded", [])),
        "removed": describe(event.changes.get("rolesRemoved", [])),
    } for event in page]
    return render(request, "workspace/staff/history.html", {
        **workspace_context(request), "account": account, "events": events, "history_page": page,
        "workspace_nav_route": "workspace_staff_list",
        "return_url": reverse("workspace_staff_list", query=directory_filters(request)),
    })
