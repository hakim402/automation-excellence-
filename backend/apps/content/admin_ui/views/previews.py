from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from wagtail.models import Revision

from workspace.context import workspace_context
from apps.brands.registry import LANGUAGES

from apps.content.models import ContentPage
from apps.content.previews import issue_grant


@never_cache
@require_POST
def create_preview(request, revision_id):
    context = workspace_context(request)
    revision = get_object_or_404(Revision, pk=revision_id)
    page_id = request.POST.get("page")
    context_page = get_object_or_404(ContentPage, pk=page_id) if (
        page_id and len(page_id) <= 19 and page_id.isascii() and page_id.isdecimal()
    ) else None
    try:
        raw, grant = issue_grant(
            request.user, revision, locale=request.POST.get("locale") or None, context_page=context_page,
        )
    except ValidationError as error:
        return render(request, "workspace/editor/preview.html", {**context, "error": " ".join(error.messages)}, status=400)
    brand = grant.page.brand
    origin = settings.FRONTEND_PREVIEW_ORIGINS.get(brand.pk)
    if not origin:
        grant.delete()
        return render(request, "workspace/editor/preview.html", {
            **context, "error": f"The preview frontend for {brand.definition.name} is unavailable in this environment.",
        }, status=503)
    frontend = f"{origin}/preview/"
    response = render(request, "workspace/editor/preview.html", {
        **context, "active_brand": brand.pk, "preview_brand": brand.definition.name, "preview_origin": origin,
        "preview_language": LANGUAGES[grant.page.locale_code],
        "preview_url": f"{frontend}?{urlencode({'locale': grant.page.locale_code, 'grant': raw})}",
    })
    response["Referrer-Policy"] = "no-referrer"
    return response
