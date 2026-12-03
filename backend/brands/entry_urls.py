from django.urls import path
from django.views.decorators.cache import never_cache
from wagtail.admin.auth import require_admin_access

from .account import WorkspaceAccountView, account_avatar
from .admin_views import home, workspace_access

urlpatterns = [
    path("", home, name="workspace_home"),
    path("account/", never_cache(require_admin_access(workspace_access(WorkspaceAccountView.as_view()))),
         name="wagtailadmin_account"),
    path("account/avatar/", never_cache(require_admin_access(workspace_access(account_avatar))),
         name="workspace_account_avatar"),
]
