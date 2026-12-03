from django.urls import reverse

from apps.brands.registry import SITES


def settings_tabs(code=None, *, can_edit=False, owner=False, active="site", locale=None):
    links = []
    if code in SITES:
        overview = reverse("workspace_brand_details", args=[code])
        site = reverse("workspace_public_settings", args=[code]) if can_edit else overview
        links.append(("site", "Site settings", site))
        if can_edit:
            settings = reverse("workspace_locale_settings", args=[code, locale or SITES[code].default_locale])
            links.append(("navigation", "Navigation", f"{settings}?section=navigation#settings-navigation"))
        links.append(("languages", "Languages", f"{overview}#settings-languages"))
        if can_edit:
            links.append(("seo", "SEO defaults", f"{settings}?section=seo#settings-seo"))
        if owner:
            links.append(("notifications", "Notifications", reverse("workspace_recipients", args=[code])))
    elif owner:
        links.extend((key, f"{site.name} settings", reverse("workspace_brand_details", args=[key])) for key, site in SITES.items())
    links.append(("account", "Account", reverse("wagtailadmin_account")))
    return [(label, url, key == active) for key, label, url in links]
