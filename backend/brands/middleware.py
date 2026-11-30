from django.http import HttpResponseForbidden

WAGTAIL_ACCOUNT_ROUTES = {
    "wagtailadmin_account",
    "wagtailadmin_logout",
    "wagtailadmin_login",
    "wagtailadmin_sprite",
    "wagtailadmin_javascript_catalog",
    "wagtailadmin_password_reset",
    "wagtailadmin_password_reset_done",
    "wagtailadmin_password_reset_confirm",
    "wagtailadmin_password_reset_complete",
}


class ScopedAdminMiddleware:
    """Only expose Wagtail account views and the project's scoped admin URLs."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view, args, kwargs):
        if not request.path_info.startswith("/admin/"):
            return None
        name = request.resolver_match.url_name or ""
        if name in WAGTAIL_ACCOUNT_ROUTES or name.startswith("workspace_"):
            return None
        return HttpResponseForbidden("This admin endpoint is unavailable.")
