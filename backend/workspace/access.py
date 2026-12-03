from django.core.exceptions import PermissionDenied
from django.http import HttpResponseForbidden
from functools import wraps


def workspace_access(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except PermissionDenied:
            return HttpResponseForbidden("You do not have access to this workspace action.")

    return wrapped
