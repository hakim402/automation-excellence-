from apps.brands.models import Brand, NotificationRecipient
from apps.brands.permissions import eligible_inquiry_users, require_owner
from django import forms
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from wagtail.admin import messages
from workspace.context import workspace_context
from workspace.settings_navigation import settings_tabs


@never_cache
@require_http_methods(["GET", "POST"])
def recipients(request, code):
    require_owner(request.user)
    context = workspace_context(request)
    brand = get_object_or_404(Brand, pk=code)
    form = forms.Form(request.POST if request.method == "POST" else None, label_suffix="")
    form.fields["recipients"] = forms.ModelMultipleChoiceField(
        queryset=eligible_inquiry_users(code).exclude(email="").order_by("email"),
        initial=brand.notification_recipients.values_list("user_id", flat=True), required=False,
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
    return render(request, "workspace/editor/create.html", {
        **context, "form": form, "heading": "Inquiry notification recipients",
        "brand": brand, "active_brand": brand.pk, "details_label": "Inquiry notification recipients",
        "submit_label": "Save recipients", "list_label": "Settings",
        "return_url": reverse("workspace_brand_details", args=[brand.pk]), "workspace_nav_route": "workspace_brand_details",
        "settings_tabs": settings_tabs(brand.pk, can_edit=True, owner=True, active="notifications"),
    })
