from django.urls import path
from django.views.decorators.cache import never_cache
from wagtail.admin.auth import require_admin_access

from workspace.account import WorkspaceAccountView, account_avatar
from workspace.dashboard import home
from workspace.login import WorkspaceLoginView
from workspace.access import workspace_access

urlpatterns = [
    path("", home, name="workspace_home"),
    path("login/", WorkspaceLoginView.as_view(), name="wagtailadmin_login"),
    path("account/", never_cache(require_admin_access(workspace_access(WorkspaceAccountView.as_view()))),
         name="wagtailadmin_account"),
    path("account/avatar/", never_cache(require_admin_access(workspace_access(account_avatar))),
         name="workspace_account_avatar"),
]
