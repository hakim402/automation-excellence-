from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.db import transaction

from .models import AccessEvent, Role, StaffAssignment
from .permissions import require_owner


@transaction.atomic
def save_staff(*, actor, account, data, assignments):
    require_owner(actor)
    created = account is None
    if created:
        account = get_user_model()()
        before = set()
        was_active = False
    else:
        account = get_user_model().objects.select_for_update().get(pk=account.pk)
        if account.is_superuser:
            raise PermissionDenied
        before = set(account.brand_assignments.values_list("brand_id", "role"))
        was_active = account.is_active

    account.username = account.email = data["email"]
    for field in ("first_name", "last_name", "is_active"):
        setattr(account, field, data[field])
    if data["temporary_password"]:
        account.set_password(data["temporary_password"])
    account.save()

    for code, role in before - assignments:
        account.brand_assignments.filter(brand_id=code, role=role).delete()
    StaffAssignment.objects.bulk_create([
        StaffAssignment(user=account, brand_id=code, role=role)
        for code, role in assignments - before
    ])
    previous = {code for code, role in before if role == Role.INQUIRY_MANAGER}
    current = {code for code, role in assignments if role == Role.INQUIRY_MANAGER} if account.is_active else set()
    if lost := previous - current:
        from apps.inquiries.workflow import revoke_inquiry_access

        revoke_inquiry_access(actor, account, lost)

    group, _ = Group.objects.get_or_create(name="Website Admin sign-in")
    group.permissions.add(Permission.objects.get(
        content_type__app_label="wagtailadmin", codename="access_admin"
    ))
    if assignments and account.is_active:
        account.groups.add(group)
    else:
        account.groups.remove(group)

    if created or before != assignments or was_active != account.is_active or data["temporary_password"]:
        AccessEvent.objects.create(
            actor=actor,
            account=account,
            action="created" if created else "changed",
            changes={
                "rolesAdded": sorted(assignments - before),
                "rolesRemoved": sorted(before - assignments),
                "active": account.is_active,
                "passwordSet": bool(data["temporary_password"]),
            },
        )
    return account
