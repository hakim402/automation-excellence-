# Project structure

Keep two independently deployable Astro apps and one Django/Wagtail backend in one repository. Use npm workspaces for the frontends and their shared packages. The paths below describe the v1 layout for implementation. [npm workspaces](https://docs.npmjs.com/cli/v11/using-npm/workspaces/)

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

Use this route tree inside each Astro app. Automex redirects `/` to `/en/`. Infinity redirects `/` to `/prs/` and also serves `/ps/` and `/en/`. Resolve the locale from the URL and render the matching published content. Django owns old paths for renamed pages. Astro returns a 301 for a resolved redirect, a localized 404 for missing content, or a localized 503 on an upstream timeout or outage. [Astro routing](https://docs.astro.build/en/guides/routing/) · [Astro endpoints](https://docs.astro.build/en/guides/endpoints/)

Both apps use `[locale]/[...path].astro` for published content and alias resolution. Home responses render the shared Home component with each brand's styles. Other published page types use the shared shell and basic CMS content pending their dedicated templates. `media/[reference].ts` serves the public logo and Home media.

~~~text
src/pages/
├── index.astro                          Redirect to the site's default language
├── [locale]/
│   ├── index.astro                      Home
│   ├── services/
│   │   ├── index.astro                  Published service directory
│   │   └── [service]/
│   │       ├── index.astro              Main service page and capability list
│   │       └── [capability].astro        Capability details and work demos
│   ├── work/
│   │   ├── index.astro                  Approved work and case studies
│   │   └── [slug].astro                  Case study detail
│   ├── about.astro
│   ├── contact/
│   │   ├── index.astro                  Contact and Request a Quote
│   │   └── submit.ts                    Same-domain quote form submission
│   └── privacy.astro
├── media/
│   └── [...asset].ts                    Authorized delivery of published media
├── preview.astro                        Private Wagtail draft preview
├── sitemap.xml.ts                       Published routes for this domain
├── robots.txt.ts                        Domain-specific crawler instructions
├── 404.astro                            Missing page
└── 500.astro                            Server error
~~~

All six services, including Cybersecurity, use the `[service]/index.astro` route. For example, `/en/services/digital-marketing/` can show the featured video, while `/en/services/digital-marketing/seo/` and `/en/services/digital-marketing/video-marketing/` use the capability route for their own demos. Wagtail determines whether each page and demo is published for that brand and language.

## Components owned by each frontend

Each app owns the page composition, navigation rendering, quote form, and brand-specific styles. Route files load published Home section data and site navigation from the API and pass them to the components.

~~~text
src/
├── middleware.ts                       Host and locale checks
├── layouts/
│   └── SiteLayout.astro                 Global styles, document lang and dir
├── components/
│   ├── layout/
│   │   ├── SiteHeader.astro
│   │   ├── SiteNavigation.astro
│   │   ├── SiteFooter.astro
│   │   └── PageMetadata.astro           Canonical, language alternates, page metadata
│   ├── home/
│   │   ├── HomeIntro.astro              Hero content and primary action
│   │   ├── HomeServices.astro           Editable intro and live service list
│   │   ├── HomeFeaturedWork.astro       Editable intro and live case studies
│   │   └── HomeContact.astro            Contact call to action
│   ├── services/
│   │   ├── ServiceGrid.astro
│   │   ├── ServiceOverview.astro        Service goal, featured video, capabilities
│   │   ├── CapabilityList.astro
│   │   └── CapabilityDetail.astro       Details, demo gallery, quote action
│   ├── work/
│   │   ├── CaseStudyGrid.astro
│   │   └── CaseStudyDetail.astro
│   └── contact/
│       ├── QuoteForm.astro               Localized form and submission ID
│       └── ProjectLocationField.astro   Country for Automex, province or city for Infinity
├── i18n/
│   ├── locales.ts                      Allowed languages and reading direction
│   └── messages/                       en.json, plus prs.json and ps.json for Infinity
├── server/
│   ├── api.ts                          Brand-scoped calls to the internal Django API
│   ├── inquiries.ts                    Quote preselection, submission and error mapping
│   ├── media.ts                        Media forwarding and video range requests
│   └── preview.ts                      Draft preview requests
└── styles/
    ├── base.css
    ├── fonts.css
    └── tokens.css
~~~

Infinity also has `src/components/layout/LanguageSwitcher.astro`, which links to the published translations of the current page. Each app keeps `astro.config.mjs`, `.env.example`, and its static `public/` directory at its own root. Editable work images and videos are delivered through the backend.

## Shared UI and API contract

~~~text
packages/
├── ui/
│   └── src/
│       ├── navigation/
│       │   ├── ActionLink.astro
│       │   ├── Breadcrumbs.astro
│       │   └── SkipLink.astro
│       ├── cards/
│       │   ├── ServiceCard.astro
│       │   └── ServiceCard.module.css
│       ├── media/
│       │   ├── DemoVideo.astro
│       │   ├── MediaGallery.astro
│       │   └── MediaFigure.astro
│       └── forms/
│           ├── FieldError.astro
│           └── FormStatus.astro
└── api-contract/
    └── src/
        ├── content.ts                  Page variants, media and canonical route results
        ├── site.ts                     Public settings, locale, navigation and sitemap
        ├── inquiries.ts                Quote selection, submission payload and confirmation
        └── errors.ts                   API error envelope and field error codes
~~~

Shared components receive labels, links, images, and captions from the frontend that uses them. They read the active site's CSS tokens and document direction. Both apps reuse `DemoVideo.astro` for the featured marketing video and individual capability demos. Each app's server code holds its own backend credential.

Use the [v1 API contract](IMPLEMENTATION-GUIDE.md#3-define-the-versioned-api-contract) for both Django responses and the shared TypeScript types. Keep representative success and failure examples in backend contract tests and check both frontends against them. Public Astro pages consume live results. The private preview route consumes a separate draft response with caching disabled.

## CSS Modules

- Put the stylesheet next to the component. For example, pair `ServiceCard.astro` with `ServiceCard.module.css`. Import the module in the component and use its exported class map. [Astro CSS Modules](https://docs.astro.build/en/guides/imports/#css-modules)
- Name classes for their role, such as `summary`, `featuredVideo`, and `quoteAction`. Keep selectors shallow and place responsive rules beside the component styles they affect.
- Start with the [brand kit CSS Modules and design token guide](../brand-kit/CSS-MODULES.md). Load the matching brand's `fonts.css`, `tokens.css`, and the app's `base.css` from the site layout. Store bundled webfonts and their licenses in the app's `src/fonts/`. Keep document defaults such as body typography in `base.css`.
- Use logical properties such as `padding-inline`, `margin-block`, and `text-align: start`. Set the document's `lang` and `dir` in the layout. Check focus order, alignment, and mixed-direction contact details in Infinity's Dari and Pashto pages.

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
