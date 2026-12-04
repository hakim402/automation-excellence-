from django.urls import reverse

from apps.brands.registry import LANGUAGES, SITES


def locale_settings_url(code, locale, section="navigation"):
    return reverse("workspace_locale_settings", args=[code, locale], query={"section": section})


def settings_tabs(code=None, *, can_edit=False, owner=False, active="site", locale=None):
    links = []
    if code in SITES:
        links.append(("site", "Site settings", reverse("workspace_brand_details", args=[code])))
        if can_edit:
            locale = locale or SITES[code].default_locale
            links.extend(
                (section, label, locale_settings_url(code, locale, section))
                for section, label in (("navigation", "Navigation"), ("seo", "SEO defaults"))
            )
        if owner:
            links.append(("notifications", "Inquiry email", reverse("workspace_recipients", args=[code])))
    elif owner:
        links.extend((key, f"{site.name} settings", reverse("workspace_brand_details", args=[key])) for key, site in SITES.items())
    return [(label, url, key == active) for key, label, url in links]


def settings_header(code, *, active="site", locale=None):
    site = SITES[code]
    locales = site.locales
    language = LANGUAGES[locale or site.default_locale]
    return {
        "settings_brand": site.name, "settings_domain": site.hostname,
        "settings_language": language,
        "settings_enabled_languages": [LANGUAGES[key] for key in locales] if not locale and len(locales) > 1 else [],
        "settings_locale_tabs": [
            (LANGUAGES[key], locale_settings_url(code, key, active), key == locale) for key in locales
        ] if locale and len(locales) > 1 else [],
    }
