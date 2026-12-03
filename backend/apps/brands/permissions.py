from django.core.exceptions import PermissionDenied

from .models import Role, StaffAssignment
from .registry import SITES

EDITOR_ROLES = {Role.EDITOR, Role.PUBLISHER}


def is_owner(user):
    return user.is_authenticated and user.is_active and user.is_superuser


def roles_by_brand(user):
    if not user.is_authenticated or not user.is_active:
        return {}
    if is_owner(user):
        return {code: set(Role.values) for code in SITES}
    roles = {}
    for brand, role in StaffAssignment.objects.filter(user=user).values_list("brand_id", "role"):
        roles.setdefault(brand, set()).add(role)
    return roles


def can_edit(user, brand):
    return bool(EDITOR_ROLES & roles_by_brand(user).get(brand, set()))


def can_publish(user, brand):
    return Role.PUBLISHER in roles_by_brand(user).get(brand, set())


def can_manage_inquiries(user, brand):
    return Role.INQUIRY_MANAGER in roles_by_brand(user).get(brand, set())


def require_owner(user):
    if not is_owner(user):
        raise PermissionDenied


def eligible_inquiry_users(brand):
    from django.contrib.auth import get_user_model
    from django.db.models import Q

    return get_user_model().objects.filter(is_active=True).filter(
        Q(is_superuser=True) | Q(brand_assignments__brand_id=brand, brand_assignments__role=Role.INQUIRY_MANAGER)
    ).distinct()
