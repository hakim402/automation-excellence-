# Final tech stack for Automex and Infinity

**Status** Selected for v1. Based on the [website requirements](../requirements/WEBSITE-REQUIREMENTS.md).

## Selected stack

Use two independently deployable Astro frontends and one Django backend with a shared Wagtail admin.

| Public domain | Frontend | Launch languages |
|---|---|---|
| `automex.tech` | Automex Astro app | English |
| `infinity-solutions.pro` | Infinity Astro app | Dari by default, Pashto, and English |

Each frontend owns its templates, release, and public URLs. Both fetch published content and submit inquiries through the same backend API. Wagtail and PostgreSQL hold the content and leads for both companies.

| Layer | Choice | Why it fits |
|---|---|---|
| Public frontends | Astro 6, TypeScript, and the Astro Node adapter on Node.js 24 LTS | Each frontend renders service pages on demand from the backend, so editors can publish changes without redeploying either website. Astro components render to HTML, keeping browser JavaScript small. [Astro server rendering](https://docs.astro.build/en/guides/on-demand-rendering/) · [Astro Node adapter](https://docs.astro.build/en/guides/integrations-guide/node/) · [Node.js release schedule](https://nodejs.org/en/about/previous-releases) |
| Styling | CSS Modules and per-brand CSS custom properties | Component styles live alongside their Astro components as `.module.css` files. Each app imports the fonts and tokens from its brand kit. The shared site layout supplies document defaults. Use CSS logical properties for left-to-right and right-to-left layouts. [Project structure](PROJECT-STRUCTURE.md#css-modules) |
| Backend and admin | Python 3.13, Django 5.2 LTS, and Wagtail 7.4 LTS | Django provides an internal JSON API and handles inquiries. Wagtail provides the page editor, revision history, and publishing workflow. Frontend previews use a private connection to Wagtail drafts. Use the latest patches in the selected release series when implementation starts. [Django support policy](https://www.djangoproject.com/download/) · [Wagtail compatibility](https://docs.wagtail.org/en/stable-7.4.x/releases/upgrading.html#compatible-django-python-versions) · [Wagtail headless support](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/headless.html) |
| Database | PostgreSQL 17 | One supported database stores both brands' pages, locale versions, staff permissions, inquiries, and pending email notifications. [PostgreSQL versioning policy](https://www.postgresql.org/support/versioning/) |
| Hosting | Nginx, two Astro Node processes, and one Django application served by Gunicorn | Both frontends can initially run on one Linux server as separate services. Nginx routes each domain to its own frontend. Leave the shared admin hostname configurable until it is confirmed. [Astro Node adapter](https://docs.astro.build/en/guides/integrations-guide/node/) · [Django and Gunicorn](https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/gunicorn/) |

## How the stack meets v1

- **Dynamic services and demos.** Both frontends use the same content structure for services and capabilities, with published content specific to each brand. Each can render its own marketing page with a featured video and its own SEO and Video Marketing demo pages. Staff edit the descriptions and media in the shared admin. [Wagtail page models](https://docs.wagtail.org/en/stable-7.4.x/topics/pages.html)
- **Three languages for Infinity.** Wagtail stores separately publishable translations. The Infinity frontend owns the language switcher, translated interface messages, and right-to-left rendering for Dari and Pashto. Automex serves English. [Astro language routing](https://docs.astro.build/en/guides/internationalization/) · [Wagtail internationalization](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/i18n.html)
- **One admin with brand-level access.** Wagtail editors work in separate brand page trees. The backend verifies each frontend's brand when serving content and media or accepting inquiries. Staff use one inbox, scoped to their assigned brands. [Wagtail multisite guide](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/multi_site_multi_instance_multi_tenancy.html)

## Project guides

- [Project structure](PROJECT-STRUCTURE.md) maps the public routes, brand-specific components, shared UI and CSS Modules, internal API, and Wagtail admin.
- [Implementation guide](IMPLEMENTATION-GUIDE.md) covers publishing, language setup, media, inquiries, and verification.
