# Implementation guide for the shared website stack

## 1. Set up the two sites

- Build and deploy an Automex Astro app for `automex.tech` and an Infinity Astro app for `infinity-solutions.pro`. Give each app its own release, configuration, and frontend process. Route only the approved public hostnames to these processes. Follow the [project structure and CSS Module conventions](PROJECT-STRUCTURE.md).
- Create one Wagtail Site record per public domain. Store each brand's home page, allowed languages, contacts, and search metadata against its own site. Use a small, versioned Django JSON API with server-side credentials that identify each frontend's brand. The API selects the Wagtail site explicitly using that identity. Build canonical URLs from the configured public domains. [Wagtail headless support](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/headless.html)
- Use a shared page tree structure under each brand's home page. Put the six service pages under Services and the capability pages under their parent service. Put case study detail pages under Work. Admin settings and inquiry records stay in the same application.
- Keep the six service keys in a shared catalog. Each brand and language has its own editable service pages. The API serves only live content for the authenticated brand and requested locale, including the service index, service and capability details, case studies, site settings, and sitemap data. Use on-demand rendering so publish and unpublish changes take effect without a frontend release. Keep alternate language links and the sitemap scoped to the current domain. [Wagtail Site and page models](https://docs.wagtail.org/en/stable-7.4.x/reference/models.html) · [Astro server rendering](https://docs.astro.build/en/guides/on-demand-rendering/)

## 2. Model the service and media workflow

| Content | Proposed use |
|---|---|
| Home page | Use predefined Hero, Services, Featured Work, and Contact sections. Editors manage localized headings, copy, calls to action, and approved media. The frontends own section layout. Resolve service and case study entries from live records and hide Featured Work when the locale has no live case studies. |
| Service page | Store the main goal, introduction, service key, and featured video placement. Keep capability ordering in the reviewed service revision and resolve the ordered references to live child pages. |
| Capability page | Store the short summary shown on the parent page, a longer description for the detail page, ordered work demos, and the quote action. |
| Work demo | Use a record scoped to a brand and language with its own publication status. Store a caption, approved media, and supporting text. Reuse it in multiple placements for that brand and language when approved. |
| Case study | Store approved project information and related services under Work. Keep the Work directory and its navigation entry public only for brand and language pairs with at least one live case study. Apply the same media delivery rules to its work examples. |
| Public site settings | Store the display name, public email and phone, and approved logo per brand. Store ordered header and footer links and fallback SEO title and description per locale. Link navigation to page identities and resolve their live localized paths. Keep notification recipients in private brand settings. |

The marketing overview can play a featured video directly. An SEO detail page can show its approved photos or video, and a Video Marketing detail page can play its own demo. Use responsive Wagtail image renditions and native HTML video with a poster, captions for speech, and playback on demand. A capability without approved media still has a description and a quote action. [Wagtail image templates](https://docs.wagtail.org/en/stable-7.4.x/topics/images.html) · [HTML video specification](https://html.spec.whatwg.org/multipage/media.html#the-video-element)

Keep media files and image renditions in private storage. Each frontend serves same-domain media URLs through the backend. Django checks the requested placement, its live page and ancestors or public site settings revision, and the media's approval for the authenticated brand and locale before handing the file to an internal Nginx location. Apply those rules to thumbnails, posters, and captions. Preserve byte-range requests for video seeking. Revalidate placement-specific responses so unpublishing one placement revokes its URL even when another one uses the same file. [Nginx internal locations](https://nginx.org/en/docs/http/ngx_http_core_module.html#internal)

## 3. Define the versioned API contract

Send HTTPS requests from the Astro servers to Django under `/api/v1/`. Use a server-side bearer credential for each frontend. Django derives the brand from the credential, validates the requested locale, and scopes lookups to both. Page paths are relative to the public domain, locale-prefixed, and end with a slash. Public canonical URLs add the configured domain. Public API responses include only live content. Draft content uses a separate preview endpoint and route.

### Endpoints

| Request | Success response |
|---|---|
| `GET /api/v1/page/?locale=…&path=…` | `200` with `{ kind: "page", page }` for live content or `{ kind: "redirect", to }` when an old path resolves to a live target. Astro turns the latter into a 301. |
| `GET /api/v1/site/?locale=…` | `200` with `{ locale, direction, siteName, publicEmail, publicPhone, logo, headerLinks, footerLinks, seoDefaults }`. Each link has `label` and `path`. `direction` is `ltr` or `rtl`. |
| `GET /api/v1/sitemap/?locale=…` | `200` with `{ entries }`. Each entry has `path` and `alternates` using the page format below. Astro combines the enabled locales for its own domain. |
| `GET /api/v1/media/<placement-asset-ref>/?locale=…` | `200` for an authorized file or `206` for a valid byte range. Forward content headers and range status through the same-domain media route. Keep storage paths private. Draft media additionally requires a valid preview grant passed by the Astro server and bound to the requested revision and placement. |
| `POST /api/v1/preview/` with `{ locale, grant }` | `200` with `{ page, site }` for the preview context. Use the authorized draft page, demo placement, or settings revision with the corresponding live context. The short-lived grant binds the brand, locale, and revision. Return `Cache-Control: no-store` for the preview and draft media. |
| `POST /api/v1/inquiries/` with the payload below | `201` for a new inquiry or `200` for an identical retry, both with `{ status: "received" }`. Astro renders the localized confirmation after either response. |

### Content fields

A page response includes `type`, `locale`, `path`, `title`, `seo`, `alternates`, and `content`. Both `seo` and `seoDefaults` have nullable `title` and `description` values. A per-page value takes precedence over its locale default. Each alternate has `locale` and `path`. Use strings for labels, summaries, and paths, ordered arrays for lists, and `null` for unavailable single values. Use empty arrays for absent list items. Render CMS rich text as sanitized HTML in explicitly named `bodyHtml` fields.

| `type` | `content` fields |
|---|---|
| `home` | `hero`, `services`, `featuredWork`, `contact`. A section has `heading`, `summary`, nullable `action` (`label` and `path`), and nullable `media`. `services` and `featuredWork` also have live `items` using the card formats below. |
| `services` | `bodyHtml`, `items`. A service card has `serviceKey`, `title`, `path`, and `summary`. |
| `service` | `serviceKey`, `goal`, `bodyHtml`, nullable `featuredVideo`, and `capabilities`. Each capability card has `capabilityRef`, `title`, `path`, `summary`, and `hasDemo`. |
| `capability` | `serviceKey`, `capabilityRef`, `summary`, `bodyHtml`, and `demos`. Each demo has `caption`, nullable `description`, and ordered `media`. |
| `work` | `bodyHtml`, `items`. A case study card has `title`, `path`, `summary`, and nullable `cover`. |
| `caseStudy` | `summary`, `bodyHtml`, `relatedServices` using service cards, and `media`. |
| `about`, `contact`, `privacy` | `bodyHtml`. The contact form and localized form labels live in Astro. |

Use `web`, `software`, `mobile`, `ai-automation`, `digital-marketing`, and `cybersecurity` as stable service keys. Use opaque stable `capabilityRef` values for quote selections. Slugs may change. Media items carry `kind` (`image` or `video`), a same-domain `url`, nullable `alt` and `caption`, nullable integer `width` and `height`, nullable `posterUrl`, and a `tracks` array with `url`, `locale`, and `label` for captions. The site `logo` uses the image format. Informative images require `alt` and videos with speech require a caption track. Draft preview may also include scoped draft-media references. Keep storage identifiers, user data, and approval notes out of public responses.

### Quote selection and errors

- Link to `/{locale}/contact/` with `service`, `capability`, and `from` query parameters as applicable. Use the stable service key, capability reference, and originating canonical path. Astro preselects only live choices for the current brand and locale. If the selection disappears, show a localized message and allow the visitor to choose again. For a direct visit, use the Contact path as the source.
- Submit `{ locale, submissionId, name, email, company, phone, description, location, sourcePath, serviceKey, capabilityRef }`. Generate a random UUID for `submissionId`. The values of `company`, `phone`, `serviceKey`, and `capabilityRef` are nullable. For Automex, `location` contains a required `countryCode` from the form's country list. For Infinity, `location` contains nullable `province` and `city`, with at least one required. Django validates the brand, locale, same-site source path, and any selected service and capability. A capability must belong to the selected service. Save the validated source path and selections with the inquiry.
- Return JSON errors as `{ code, fields }` with `fields` mapping field names to stable codes or holding an empty object. Use `400 invalid_request` for malformed requests or an invalid locale, `401 unauthorized` for absent or invalid service credentials, `403 forbidden` for disallowed credentials or preview grants, and `404 not_found` for content outside the live authenticated scope. Use `409 submission_conflict` for a changed retry, `422 validation_failed` with field codes such as `required`, `invalid_email`, `invalid_location`, or `invalid_selection`, and `429 rate_limited` with `Retry-After`. Use `503 unavailable` for temporary upstream failures. Astro localizes messages and renders a 503 for backend timeouts. Keep backend diagnostics on the server.

### URL changes and compatibility

- On publication, record the former canonical path for each changed live route, including live descendants whose paths changed. Scope old paths to the brand and locale. Resolve aliases by their target page identity to the current live path in one hop. Reserve old paths against reuse by other pages. If a page reclaims its former canonical path, serve it directly. Set redirect responses to `no-store` and serve 404 when the target or its required parent is unpublished. Keep sitemaps and links on current paths.
- Add fields without breaking existing consumers. Use contract fixtures for both frontends and keep field removals or meaning changes for a new API version. Deploy compatible backend changes before frontends that depend on them.

## 4. Configure Infinity's languages

| Site | Public URL prefixes | Default | Reading direction |
|---|---|---|---|
| `automex.tech` | `/en/` | Root redirects to `/en/` | Left to right |
| `infinity-solutions.pro` | `/prs/`, `/ps/`, `/en/` | Root redirects to `/prs/` | Dari and Pashto read right to left. English reads left to right. |

- Start with Wagtail's built-in Simple Translation workflow. Link the three Infinity homepages as translations and create draft translations for the pages under them. The Editor submits each draft for Publisher review. The language switcher lists only published counterparts on the current brand. A missing translation stays out of the switcher and sitemap. A direct request for it returns a localized 404. [Wagtail translation workflow](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/i18n.html#translation-workflow)
- Keep localized editable navigation labels in the CMS. Keep menu controls, form labels, validation, confirmations, and error messages in the Infinity frontend. Register `prs` for Dari and `ps` for Pashto in Wagtail, and supply any missing language metadata used by its editor. Use the URL locale on the frontend and require that locale explicitly in backend content requests. [Astro language routing](https://docs.astro.build/en/guides/internationalization/) · [IANA language registry](https://www.iana.org/assignments/language-subtag-registry/language-subtag-registry) · [Django 5.2 language metadata](https://github.com/django/django/blob/stable/5.2.x/django/conf/locale/__init__.py)
- Set the page's `lang` and `dir` from its active locale. Use CSS logical properties for layout and direction-aware handling for phone numbers, email addresses, and mixed-language text. Review Dari and Pashto copy with speakers of each language and check the full contact flow on mobile.

## 5. Configure the shared admin

- Apply the [v1 role matrix](../requirements/WEBSITE-REQUIREMENTS.md#4-shared-admin-and-inquiry-requirements) to both Wagtail page permissions and custom admin actions. Scope Wagtail page trees to each assigned brand's language branches. Apply the same brand and role checks to direct record URLs, updates, previews, media selection, dashboard queries, and the inquiry inbox. The header selects one authorized company. Default to Automex when accessible and use Infinity for Infinity-only staff. Keep dashboard metrics in the selected company and scope cross-company list filters by role. [Wagtail multisite guide](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/multi_site_multi_instance_multi_tenancy.html) · [Wagtail admin viewsets](https://docs.wagtail.org/en/stable-7.4.x/reference/viewsets.html)
- Use Wagtail revisions and review for pages. Apply equivalent revision and review rules to demos and public site settings. Publishing approves a specific submitted revision. Return edited submissions to Draft for further review. Keep the live revision and its media in use until publication succeeds or a Publisher unpublishes the record. Restoring a prior revision creates a draft. Record actor, time, and transition for review and publication. Record actor and time for role and inquiry assignment changes and inquiry status changes.
- Publish the display name, public contact details, and logo per brand. Publish navigation and SEO defaults per locale. Check that menu and Home links resolve to live pages for the selected locale. Keep domain and language configuration read-only in the admin. Keep staff access and notification recipients in separate Owner-only controls. Use Wagtail's self-service account management for each staff member.
- Compute dashboard metrics from PostgreSQL. Show New inquiries and their unassigned subset, current revisions in review, one missing translation per enabled locale without a live counterpart to a live default-language page, and one count per accessible live page and locale. Use four completed Monday-to-Sunday weeks in UTC for inquiry charts and the four weeks before those for comparison. Count each saved inquiry once. Show recent inbox and publishing activity and actionable items such as missing translations, media awaiting review, and unassigned inquiries. Hide sections the current role lacks permission to view.
- Issue a short-lived draft preview grant from Wagtail after checking editor access. Open the preview in the matching Astro frontend. Keep preview grants in the server-side preview context after handoff so draft media can load without exposing a grant in the asset URL. Keep preview content out of public endpoints and caches. [Wagtail headless preview](https://docs.wagtail.org/en/stable-7.4.x/advanced_topics/headless.html)

## 6. Handle inquiry retries, delivery, and retention

1. Post the form to the current frontend domain. Check origin and apply spam throttling before forwarding the request. Keep the same form submission ID across retries after a timeout. In Django, store a unique key per brand and submission ID and a digest of the normalized payload. After authentication and basic payload validation, check for an existing retry before rechecking current page availability. The same payload returns the original result for 24 hours. A changed payload returns a conflict and the form preserves the visitor's inputs for resubmission with a fresh ID. A duplicate arriving concurrently must resolve to the same record.
2. Save the inquiry, retry record, and one pending notification job in the same PostgreSQL transaction. The worker locks each job while processing it and uses the active inquiry recipients for that brand. Set a stable message ID for retries. Send a link to the authorized Wagtail inbox entry and keep the visitor's contact details and message in the admin. [Django transactions](https://docs.djangoproject.com/en/5.2/topics/db/transactions/) · [Django email](https://docs.djangoproject.com/en/5.2/topics/email/)
3. Attempt delivery on the next worker run. After a failure, schedule retries after 5 minutes, 30 minutes, and 2 hours, each measured from the preceding failed attempt. Mark the job Failed when retries are exhausted or when the brand has no eligible recipient. Keep the inquiry visible with delivery status. Alert the Owner through the independent operations alert channel using the brand and an internal reference. An Inquiry Manager or Owner may requeue that job. Record the actor and time.
4. Run a daily retention sweep. Delete closed inquiries 12 months after their latest closure and flag open inquiries for Owner review after 12 months without staff activity. Support early deletion by the Owner and clear linked notes, status history, pending email, and retry data. Expire successful retry keys after 24 hours independently of inquiry retention. Avoid inquiry payloads in logs, email, and operational alerts. Keep deletion audit records limited to an opaque inquiry ID, brand, actor or scheduled job, and timestamps.

## 7. Prepare staging, recovery, and monitoring

Keep the Astro processes separate and reach the shared API over the private network. Confirm the Wagtail hostname before launch. Record service versions, configuration references, routine checks, and contact ownership in the release and recovery runbook. Check page load and video playback from Afghanistan. [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)

| Area | Launch procedure |
|---|---|
| Backups | Keep daily, paired PostgreSQL and private media snapshots encrypted off-server, with 30 days of rolling retention. Store recovery keys separately. Take a new recovery point before a risky migration. |
| Restore | Restore the matching database and media into an isolated environment. Disable delivery and scheduled jobs during the drill. Keep a separate record of deleted inquiry IDs until all snapshots that could contain them expire. Reapply those deletions before reopening a restored system. Verify both brands' pages, media, staff access, and inboxes. Review restored pending notifications before re-enabling delivery. Record the elapsed restore time and result. |
| Rollback | Roll back either Astro app to its previous artifact and configuration and verify both domains. Keep Django migrations compatible with the preceding backend release so the app can roll back while retaining new inquiries. Stage destructive changes outside the rollback window. For an incompatible schema change, use the tested recovery procedure and reconcile writes made since the recovery point before reopening. |
| Monitoring | Probe each public domain with a representative dynamic page. Monitor private Django readiness, database connectivity, sustained 5xx errors, stalled or failed inquiry jobs, and backup freshness. Alert the primary and backup operations contacts through a channel independent of inquiry email. Route terminal inquiry delivery failures to the Owner and test all alert paths in staging. |

## 8. Verify the highest-risk flows first

1. Release one frontend at a time in staging and verify that the other frontend stays available. Check the default redirects, all three Infinity languages, right-to-left forms, and correct brand and language on each sitemap.
2. Publish a marketing overview, an SEO page with images, and a Video Marketing page with a playable demo. Check draft preview, publish, unpublish, and direct page and media URLs for each brand and language.
3. Use Owner, Editor, Publisher, and Inquiry Manager accounts. Verify role-scoped dashboard totals and settings, private direct links, and review transitions. Check that a frontend credential for one brand cannot retrieve the other brand's records or submit inquiries on its behalf.
4. Edit a live page, change its slug, and verify the existing version stays visible during review. Publish the replacement, check the old URL, current canonical, and sitemap, then unpublish and check both paths and their media. Verify that both frontends handle the same API fixtures and show a localized 503 when the backend times out.
5. Submit an Infinity inquiry from a Pashto capability page. Verify the saved brand, language, service, capability, and location. Retry it after a timeout and send simultaneous duplicates. Verify one inquiry and one job. Test a changed payload, terminal delivery failure, alert routing, manual retry, and a retention sweep on expired closed inquiries.
6. Rehearse independent frontend rollback and shared backend rollback in staging. Restore a database and media pair, verify inquiry deletions still apply, and confirm recovery and monitoring evidence before launch.
