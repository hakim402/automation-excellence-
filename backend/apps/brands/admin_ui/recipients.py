from apps.brands.models import Brand, NotificationRecipient
from apps.brands.permissions import eligible_inquiry_users, require_owner
from apps.inquiries.replies import reply_identity
from django import forms
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from wagtail.admin import messages
from workspace.context import workspace_context
from workspace.settings_navigation import settings_header, settings_tabs


@never_cache
@require_http_methods(["GET", "POST"])
def recipients(request, code):
    require_owner(request.user)
    context = workspace_context(request)
    brand = get_object_or_404(Brand, pk=code)
    eligible = eligible_inquiry_users(code).exclude(email="").order_by("first_name", "last_name", "email")
    form = forms.Form(request.POST if request.method == "POST" else None, label_suffix="")
    form.fields["recipients"] = forms.ModelMultipleChoiceField(
        queryset=eligible, initial=brand.notification_recipients.values_list("user_id", flat=True),
        required=False, label="Notification recipients",
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            Brand.objects.select_for_update().get(pk=code)
            selected = set(form.cleaned_data["recipients"].values_list("pk", flat=True))
            current = set(brand.notification_recipients.values_list("user_id", flat=True))
            brand.notification_recipients.filter(user_id__in=current - selected).delete()
            NotificationRecipient.objects.bulk_create([
                NotificationRecipient(brand=brand, user_id=pk) for pk in selected - current
            ])
        messages.success(request, "Notification recipients saved.")
        return redirect("workspace_recipients", code=code)
    selected = {str(pk) for pk in (form["recipients"].value() or [])}
    staff = [(user, str(user.pk) in selected) for user in eligible]
    return render(request, "workspace/settings/inquiry_email.html", {
        **context, **settings_header(code), "form": form, "heading": "Inquiry email",
        "active_brand": code, "workspace_nav_route": "workspace_brand_details",
        "staff_recipients": staff, "recipient_count": sum(checked for _, checked in staff),
        "reply_addresses": reply_identity(code),
        "settings_tabs": settings_tabs(code, can_edit=True, owner=True, active="notifications"),
    })
