import math
import unicodedata
from datetime import timedelta

from django.db import transaction
from django.utils.crypto import salted_hmac
from django.utils.decorators import method_decorator
from django.utils.timezone import now
from django.utils.translation import gettext as _
from django.views.decorators.debug import sensitive_post_parameters
from wagtail.admin.views.account import LoginView

from apps.brands.models import AdminLoginAttempt


ATTEMPT_LIMIT = 5
ATTEMPT_WINDOW = timedelta(minutes=5)
RETRY_DELAY = timedelta(seconds=3)
REPEATED_RETRY_DELAY = timedelta(seconds=15)


@transaction.atomic
def reserve_attempt(key):
    timestamp = now()
    attempt, _ = AdminLoginAttempt.objects.select_for_update().get_or_create(
        key=key, defaults={"window_ends_at": timestamp + ATTEMPT_WINDOW},
    )
    timestamp = now()
    if attempt.retry_at and attempt.retry_at > timestamp:
        return None, math.ceil((attempt.retry_at - timestamp).total_seconds())
    if attempt.window_ends_at <= timestamp:
        attempt.window_ends_at = timestamp + ATTEMPT_WINDOW
        attempt.attempts = 0
    attempt.attempts += 1
    delay = REPEATED_RETRY_DELAY if attempt.attempts >= ATTEMPT_LIMIT else RETRY_DELAY
    attempt.retry_at = timestamp + delay
    attempt.save(update_fields=["window_ends_at", "attempts", "retry_at"])
    return attempt, 0


class WorkspaceLoginView(LoginView):
    @method_decorator(sensitive_post_parameters())
    def post(self, request, *args, **kwargs):
        form = self.get_form()
        username = form.data.get("username", "").strip()
        max_length = form.fields["username"].max_length
        if not username or not form.data.get("password") or (max_length and len(username) > max_length):
            return self.form_valid(form) if form.is_valid() else self.form_invalid(form)

        normalized = unicodedata.normalize("NFKC", username).casefold()
        key = salted_hmac("workspace-admin-login", normalized, algorithm="sha256").hexdigest()
        attempt, wait = reserve_attempt(key)
        if wait:
            # Re-render an unbound form so the cooldown never checks the password.
            kwargs = self.get_form_kwargs()
            kwargs.pop("data", None)
            kwargs.pop("files", None)
            kwargs["initial"] = {**kwargs["initial"], "username": username, "remember": form.data.get("remember")}
            context = self.get_context_data(form=self.get_form_class()(**kwargs))
            context["login_cooldown"] = _("Too many sign-in attempts. Wait %(seconds)s seconds and try again.") % {
                "seconds": wait,
            }
            response = self.render_to_response(context, status=429)
            response["Retry-After"] = str(wait)
            return response

        if form.is_valid():
            # Preserve any newer attempt recorded while authentication was in progress.
            AdminLoginAttempt.objects.filter(
                pk=key, window_ends_at=attempt.window_ends_at, attempts=attempt.attempts,
            ).delete()
            return self.form_valid(form)
        return self.form_invalid(form)
