# Project structure

Keep two independently deployable Astro apps and one Django/Wagtail backend in one repository. Use npm workspaces for the frontends and their shared packages. The frontend paths below describe the current workspace and identify planned route work. [npm workspaces](https://docs.npmjs.com/cli/v11/using-npm/workspaces/)

## Repository layout

~~~text
.
├── apps/
│   ├── automex/             Astro app for automex.tech
│   └── infinity/            Astro app for infinity-solutions.pro
├── backend/                One Django service and Wagtail admin
├── packages/
│   ├── ui/                  Shared Astro components and their CSS Modules
│   └── api-contract/        Shared TypeScript response types and error codes
├── requirements/           Website requirements
├── services/               Service reference material
├── tech-stack/              Architecture and implementation guides
├── operations/             Planned release, rollback, and data recovery runbook
├── package.json             npm workspace configuration
└── package-lock.json        Frontend and shared package versions
~~~

## Frontend pages and routes

Both apps use the following entry points. Automex redirects `/` to `/en/`. Infinity redirects `/` to `/prs/` and also serves `/ps/` and `/en/`. Django resolves published paths and aliases. Astro renders the current locale, a 301 for an alias, a localized 404 for missing content, or a localized 503 for an upstream failure.

~~~text
apps/<brand>/
├── astro.config.mjs
├── .env.example
├── public/                         Static icons and other app assets
└── src/
    ├── pages/
    │   ├── index.astro             Redirect to the default locale
    │   ├── [locale]/[...path].astro Published content and alias resolution
    │   └── media/[reference].ts    Same-origin delivery of approved media
    ├── i18n/
    │   ├── locales.ts              App configuration and allowed locales
    │   └── messages/               Localized frontend interface text
    └── server/api.ts               Brand-scoped client and server-only settings
~~~

The localized route imports brand fonts and tokens, calls the shared route resolver, and passes the result to the shared layout. Home, the Services directory, service detail, and capabilities use dedicated renderers. The remaining published page types use the basic CMS content layout pending their template work in FE-06. Add these renderers through the localized route so they keep the same brand, locale, and alias resolution. The [public design inventory](../designs/public-website/README.md#page-inventory) lists the visitor-facing URLs. [Frontend plan](../plans/frontend/v1-development.md)

Contact submission, draft previews, sitemap, robots rules, and dedicated error templates are planned in FE-07–FE-09. Keep separate endpoints where the feature needs a distinct HTTP method, response format, or access boundary.

## Shared UI and API contract

~~~text
packages/
├── ui/src/
│   ├── site/
│   │   ├── SiteLayout.astro         Document direction, metadata, header and footer
│   │   ├── SiteLayout.module.css    Shared gutters and document styles
│   │   ├── routing.ts              Locale, published routes, and media forwarding
│   │   └── types.ts                App and route types
│   ├── home/
│   │   ├── HomePage.astro          Hero, Services, Featured Work, and quote panel
│   │   └── HomePage.module.css     Home layout and section styles
│   ├── services/
│   │   ├── ServicesDirectory.astro Published introduction and ordered service list
│   │   ├── ServiceDetail.astro     Service overview, capability sections, gallery, and quote action
│   │   ├── DetailHero.astro        Full-width image, video, and branded artwork hero variants
│   │   ├── service-routing.ts      Published parent path and quote preselection query
│   │   └── ServiceGrid.astro       Service cards shared with Home
│   ├── cards/Card.module.css       Shared card and arrow styles
│   ├── contact/QuotePanel.astro    Published Home Contact panel shared with the directory
│   ├── navigation/
│   │   ├── SiteHeader.astro
│   │   ├── LanguageSwitcher.astro
│   │   └── NavigationIcon.astro
│   └── media/MediaFigure.astro     Images, video, posters, and caption tracks
└── api-contract/
    ├── fixtures/                   Examples for successful and failed requests
    └── src/                        TypeScript contracts and server-only API client
~~~

Keep shared markup and styles in `packages/ui`. Pass copy, links, and approved media into components from published API results or locale messages. Use the same component across both apps when the layout and interaction match, with brand tokens for visual differences. [Home design patterns](../designs/public-website/README.md#reuse-the-home-design-patterns) · [v1 API contract](../packages/api-contract/FRONTEND-INTEGRATION.md)

## CSS Modules

- Put each component’s `.module.css` beside its Astro file. Name classes by their role, keep selectors shallow, and place responsive rules with the relevant styles.
- Import approved fonts and tokens from the [brand kit](../brand-kit/CSS-MODULES.md). The shared layout defines document defaults and sets `lang`, `dir`, and `data-brand`.
- Use logical properties such as `padding-inline`, `margin-block`, and `text-align: start`. Check focus order, alignment, and mixed-direction contact details in Infinity's Dari and Pashto pages.

## Shared backend and Wagtail admin

~~~text
backend/
├── manage.py
├── config/
│   ├── settings/                        Shared, local, and production settings
│   ├── urls.py                          Wagtail admin and internal API routing
│   └── wsgi.py
├── brands/
│   ├── models.py                        Brand identity, staff assignments and notification policy
│   ├── permissions.py                   Role and brand checks shared by all admin actions
│   ├── admin_views.py                   Brand selector, dashboard and owner-only settings
│   ├── wagtail_hooks.py                 Shared admin screen registration
│   └── migrations/
├── content/
│   ├── models/                          Service catalog, pages, demos and revisioned site settings
│   ├── publishing.py                    Review, approval and live brand and locale selection
│   ├── routes.py                        Live paths and scoped redirect resolution
│   ├── media.py                         Checks for published and preview media
│   ├── wagtail_hooks.py                  Content and demo admin registration
│   └── migrations/
├── inquiries/
│   ├── models.py                        Inquiries, notes, status history, retry keys and notification jobs
│   ├── forms.py                         Server-side quote validation
│   ├── admin_views.py                    Brand-scoped inbox, delivery status and manual retry
│   ├── wagtail_hooks.py                  Inbox entry in the Wagtail menu
│   ├── management/commands/             Email delivery, retries and retention sweep
│   └── migrations/
├── api/
│   └── v1/
│       ├── urls.py
│       ├── content.py                   Live page, redirect, site and sitemap responses
│       ├── media.py                     Media delivery after access checks
│       ├── preview.py                   Authorized draft retrieval
│       └── inquiries.py                 Idempotent quote submission
└── tests/                               Role isolation, publication, API contract and inquiry lifecycle
~~~

In Wagtail, staff browse the assigned brand and language page trees and use the role-scoped dashboard. Represent localized public settings as revisioned data for each language, including localized navigation and SEO defaults. Keep shared brand settings such as public contacts and logo revisioned at the brand level. Store notification recipients and staff assignments as private operational records. Inquiry staff use the same admin shell and see only their assigned brand inboxes. The backend applies the same permission checks to counts, lists, direct records, previews, and media.

## Release boundaries

- Release `apps/automex/` to `automex.tech` and `apps/infinity/` to `infinity-solutions.pro` as separate services with separate runtime settings.
- Release `backend/` as one service with one PostgreSQL database and one Wagtail admin. Keep staff access, content publication, and inquiry storage there.
- Verify both frontend builds when changing shared UI or API types. Keep backend changes compatible with both deployed apps so either frontend can be released on its own.
- Cover publication, permissions, and inquiry delivery in backend integration tests. Put route and quote flow smoke checks in each app's `tests/` folder. Include right-to-left checks in Infinity's test set.
- Keep the release inventory, monitoring and alert routing, backup restore, and rollback steps in the planned `operations/RUNBOOK.md`. Keep each frontend's previous artifact and matching configuration available for independent rollback. Keep backend migrations compatible with the previous supported release during the rollback window.
