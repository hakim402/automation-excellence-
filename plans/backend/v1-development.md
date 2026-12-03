# v1 backend and admin development plan

**Status** Local backend implementation and fixture acceptance passed. Hosted backend acceptance, live frontend integration, and joint staging remain pending.

Serve Automex English and Infinity Dari, Pashto, and English through one versioned internal API. Keep each brand's content, staff actions, media, and inquiries scoped on the server. Manage both sites through one Wagtail admin.

**Inputs** [v1 requirements](../../requirements/WEBSITE-REQUIREMENTS.md) · [Agent guide](../../AGENTS.md) · [Selected stack](../../tech-stack/README.md) · [Project structure](../../tech-stack/PROJECT-STRUCTURE.md) · [Implementation guide](../../tech-stack/IMPLEMENTATION-GUIDE.md) · [Admin mockups](../../designs/admin-dashboard/README.md) · [Brand kits](../../brand-kit/BRAND-GUIDELINES.md) · [Frontend v1 plan](../frontend/v1-development.md)

Start BE-01 alongside FE-01. Publish the shared fixtures early so the frontend can build while features are in development. Before each admin UI step, open its listed design references and follow the review workflow in the agent guide. As development starts, record the date, step ID, status, actual checks, and unresolved work in `progress/backend/v1-development.md` using the [backend progress format](../../progress/backend/README.md). Update each step's status after its acceptance checks.

## 1. BE-01 — Set up Django, PostgreSQL, and the API fixtures

**Status** Complete. **Requirements** §1, API-01, OPS-01. **Depends on** The selected stack and project structure.

Create the shared Django and Wagtail project with local, staging, and production settings. Set up PostgreSQL migrations and environment-based credentials. Agree the documented request, response, and error examples for pages, settings, media, previews, sitemap, and inquiries. Share those fixtures with FE-01.

Use `backend/.env` for local configuration with `automex_infinity_db` and `postgres` as the defaults in the example. The local database password is entered by the project owner. Run the empty-database acceptance on the named PostgreSQL 17 development database. Keep the four supported brand and locale combinations in `packages/api-contract/fixtures` for FE-01. See the [verification record](../../progress/backend/v1-development.md#2026-11-30--be-01--complete).

**Acceptance checks**

- Run migrations on an empty development database and start the backend and Wagtail admin from the documented setup. Confirm environment examples contain placeholders and shared secrets are loaded only at runtime.
- Review representative fixtures for both brands and all supported locales. Confirm the documented live, missing, redirect, and inquiry error formats are usable by both frontends.

1. **BE-01.1 — Restore local PostgreSQL connectivity.** **Status** Complete. Remove the staging SSL override from the private loopback development configuration and document the local setting in the [backend setup guide](../../backend/README.md#local-setup). Verify migration status, database readiness, and the Wagtail sign-in page on port 8000.

## 2. BE-02 — Create brand scopes, locales, staff roles, and admin shell

**Status** Complete. **Requirements** §1, ADM-05, ADM-07, API-01. **Depends on** BE-01. **Design** [Sign-in review](../../progress/backend/admin-ui-polish.md#2026-11-30--aui-20--complete) · [Brand selector](../../designs/admin-dashboard/references/21-brand-selector.png) · [Users and access](../../designs/admin-dashboard/references/19-users-and-access.png) · [Add user](../../designs/admin-dashboard/references/20-add-user.png)

Set up one Wagtail Site and scoped page tree per brand, with its allowed locale branches. Bind each frontend credential to its brand. Add the branded admin shell, Owner access, scoped Editor, Publisher, and Inquiry Manager roles, and self-service account controls. Derive available workspaces from permissions and audit staff access changes.

Use the Django superuser created by the operator for the initial Owner. Store scoped role assignments separately from Wagtail's global admin sign-in permission. Route workspace screens through role-checked Wagtail admin views and use Wagtail's account controls. Keep stock content and picker endpoints closed until scoped replacements are available. Bootstrap site and locale trees through a repeatable Django command. Bind opaque bearer tokens to the site registry using separate runtime values.

**Acceptance checks**

- Verify Automex supports only English and Infinity supports Dari, Pashto, and English. Try the other brand's admin URL as a scoped staff user. Verify each frontend credential resolves to its assigned brand and rejects disallowed locales.
- Test each staff role, a combined role, and the Owner. Confirm a brand-limited user cannot switch to or assign a role for the other brand. Verify users with access to both see All brands with each brand's role limits applied.

## 3. BE-03 — Model content, translations, and review

**Status** Complete. **Requirements** SVC-01–SVC-04, ADM-01–ADM-05, ADM-07–ADM-08. **Depends on** BE-02.

Model Home sections, Services, the six shared service keys, service pages, capabilities with stable references, case studies, and company pages. Store approved site identity and contacts at the brand level and navigation and SEO defaults at the locale level. Link translations, record capability ordering in revisions, and apply Draft → In Review → Published for pages and public settings. Audit transitions and preserve the live revision while an edit is pending.

Use Wagtail page and settings revisions, enforce brand and locale at the page-tree boundary, and keep the stable capability reference independent of the URL slug. Review applies to an exact revision and a newer draft must be resubmitted. Keep the service catalog keys separate from each site's editorial records. Use approved content only for real publication and use synthetic records for acceptance.

**Acceptance checks**

- Create the service catalog under both brands and link representative Infinity translations. Publish one capability and replace its copy and ordering in a draft. The live view changes only after an authorized Publisher approves the submitted revision.
- Return a revision with feedback, resubmit it, and restore an earlier version as a draft. Verify actor and time on each transition. Direct publish by an Editor fails.
- Verify required parent content and the active brand and locale determine public visibility. A publication change in one locale has no effect on independently live counterparts.

## 4. BE-04 — Build approved demo placements and private media delivery

**Status** Complete for local backend acceptance. **Requirements** SVC-02–SVC-04, ADM-01–ADM-03, ADM-08, API-01. **Depends on** BE-03. **Design** [Work Demos](../../designs/admin-dashboard/08-work-demos.png) · [Media Library](../../designs/admin-dashboard/09-media-library.png) · [Media and demo picker](../../designs/admin-dashboard/references/15-media-and-demo-picker.png)

Store originals and renditions privately. Review demos and their placement references by brand and locale. Keep captions, image alt text, speech caption tracks, client approval, and demo labels with the relevant records. Deliver authorized files through private Nginx locations, with scoped references for images, video, posters, captions, and thumbnails.

Keep media files in brand-scoped private storage. Use revisioned demos and page placements so replacement drafts preserve existing public access. Include each placement in the asset reference and recheck the current live page, locale, and demo on every read. Verify byte-range delivery locally and the Nginx handoff when using reverse-proxy settings.

**Acceptance checks**

- Publish approved images and a video for the Marketing overview, SEO, and Video Marketing. Verify an image rendition loads and a seekable video responds to a range request. Reject publication where required accessibility or approval information is missing.
- Reuse an approved demo in two placements, then unpublish one placement or its parent. Direct access to that placement and its derived assets fails while the other approved placement remains available.
- Verify draft, cross-brand, and wrong-locale media cannot load through public requests. Use approved, redacted or clearly labeled material for any Cybersecurity examples.

## 5. BE-05 — Expose the live API and scoped URL redirects

**Status** Complete. **Requirements** §1, SVC-01–SVC-04, ADM-02, ADM-05, API-01–API-02. **Depends on** BE-03–BE-04.

Implement the versioned page, site settings, and sitemap endpoints using the contract. Resolve live content only for the authenticated brand and locale, including navigation, published language alternates, current canonical paths, and Work visibility. Record changed canonical paths at publication, including affected descendants, and resolve old paths directly to the current live target.

Compute navigation and alternates from the same live page set as route resolution. Store former paths against stable page identities inside the publication transaction. Reserve aliases within their brand and locale and allow the original page to reclaim them. Verify Django responses against the shared fixture shapes with local content.

**Acceptance checks**

- Compare real responses with the shared fixtures and check all page variants, error envelopes, and nullable fields. Reject wrong-brand credentials, unpublished records, and missing translations. Verify public responses omit private storage and staff data.
- Publish successive slug changes and verify old paths resolve in one hop. Unpublish a parent and verify its old and current routes and dependent content are unavailable. Confirm same-path records in the other brand or locale remain available.
- Publish the first case study and unpublish the last one in an Infinity locale. Check the Work route, Home feature, navigation, alternates, and sitemap changes for that locale. Verify revised Home and settings payloads appear once published.

### BE-05.1 — Prepare content and media for the service redesign

**Status** Locally verified and deployed to staging. See the [local verification](../../progress/backend/v1-development.md#2026-12-01--be-051--service-redesign-backend-ready-for-deployment) and [staging release record](../../progress/backend/v1-development.md#2026-12-01--be-117--service-and-capability-media-backend-deployed). Covers Automex English and Infinity Dari, Pashto, and English under [SVC-02, SVC-03, and ADM-01](../../requirements/WEBSITE-REQUIREMENTS.md). Reuses the [service and capability editors and demo picker](../../designs/admin-dashboard/README.md#service-and-capability-media-placements), versioned JSON media placements, and BE-04 delivery checks. The backend release precedes the [frontend redesign](../frontend/v1-development.md#fe-053--redesign-service-and-capability-pages).

Add optional service and capability hero placements and a separate capability placement for the parent service. Expose additive hero media, sanitized capability details, and a single approved preview asset per capability while preserving the existing featured video and gallery fields. Existing featured videos and gallery content supply fallback media. Preserve publication and preview permissions and keep the layout in the frontend.

**Acceptance checks** Save and publish the new placements from the workspace editor. Verify draft isolation, first-asset selection, fallback, legacy responses, same-brand and same-locale delivery, and revocation. Run the backend suite and verify both current Astro apps still build and pass checks against the shared contract.

### BE-05.2 — Select uploaded videos for service heroes

**Status** Locally verified and deployed to staging. See the [local verification](../../progress/backend/v1-development.md#2026-12-02--be-052--service-hero-video-picker-ready-for-deployment) and [staging release](../../progress/backend/v1-development.md#2026-12-02--be-118--service-hero-video-picker-deployed). Covers Automex English and Infinity Dari, Pashto, and English under [SVC-03, ADM-01, ADM-03, and API-01](../../requirements/WEBSITE-REQUIREMENTS.md). Reuse the service hero editor and existing media picker. The previous picker omitted video uploads until staff manually created a Work Demo for the same brand and locale. It also requested video metadata before playback.

Show the brand’s uploaded videos in the service hero picker. Save the selection as a Work Demo draft in the service’s language and preserve its caption, review, and publication requirements. Load video in the picker on demand. Keep the media API and existing placements compatible.

**Acceptance checks** Select an uploaded video from the service editor, verify that the new draft belongs to the service locale, and check that a foreign brand’s asset cannot be selected. Confirm that the prior live hero stays available during review, the video serves after approval, and the picker does not start a video download before playback.

### BE-05.3 — Show uploads in both service hero video fields

**Status** Locally verified and deployed to staging. See the [local checks](../../progress/backend/v1-development.md#2026-12-02--be-053--featured-video-upload-fix-ready-for-deployment) and [hosted verification](../../progress/backend/v1-development.md#2026-12-02--be-119--featured-video-upload-fix-deployed). The hosted Website & Web Services editor has two fields that supply its hero. The first fix added uploads to **Hero media**. The adjacent **Featured video** field still offered only Work Demos, and the **Hero media** picker listed older demos ahead of uploads. Under [SVC-03, ADM-01, and ADM-03](../../requirements/WEBSITE-REQUIREMENTS.md), reuse the existing picker and publication workflow to show uploaded videos first in both fields on Automex English and Infinity Dari, Pashto, and English service pages.

**Acceptance checks** Both fields show and accept same-brand uploads, and a video chosen in both fields creates one locale-scoped Work Demo draft. Confirm that foreign-brand uploads remain unavailable and an approved featured upload supplies the hero when Hero media is empty. Verify both fields in the exact hosted service editor.

### BE-05.4 — Include case study covers in gallery media

**Status** Verified and deployed to the shared VPS backend. See the [regression results](../../progress/backend/v1-development.md#2026-12-02--be-054--case-study-gallery-local-verification) and [hosted checks](../../progress/backend/v1-development.md#2026-12-02--be-054--case-study-gallery-api-deployed). **Requirements** §1, ADM-03–ADM-05, API-01. **Depends on** BE-04. Supports [FE-06.1](../frontend/v1-development.md#fe-061--show-published-case-study-galleries) for Automex English and Infinity Dari, Pashto, and English.

Case study detail responses omit the published image in the Cover placement. Put the same image used by the Work card first in the case study’s existing `media` array, followed by the media in gallery order. Keep the established scoped asset URLs, captions, and publication checks. Verify mixed galleries, image and video delivery, and revocation when a cover is unpublished.

### BE-05.5 — Expose published images for layered Work cards

**Status** Verified locally. See the [backend checks](../../progress/backend/v1-development.md#2026-12-03--be-055--published-supporting-images-for-work-cards). **Requirements** [ADM-04 and API-01](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** Automex English and Infinity Dari, Pashto and English. Supports [FE-06.3](../frontend/v1-development.md#fe-063--use-published-work-card-images-with-illustration-fallback).

1. Add `supportingImages` to the Home and Work case study cards. With a published cover, select the first two unique published gallery image files in editorial order, excluding the cover file. Return an empty list when a pair is unavailable.
2. Check exact selection, duplicates, draft and publication isolation, and scoped delivery. Preserve the case study detail response.

## 6. BE-06 — Issue scoped draft previews

**Status** Complete for backend fixture acceptance. **Requirements** ADM-01–ADM-02, ADM-08, API-01. **Depends on** BE-02, BE-04, and BE-05.

Issue short-lived preview grants after checking staff access. Bind each grant to the brand, locale, and requested revision. Return draft page, demo placement, or settings data with its page and site context. Authorize draft media through the same preview context and keep all responses out of caches.

Issue five-minute opaque grants from a Wagtail admin action and store their digests. Retain the exact page and selected demo revision IDs in the grant. Recheck staff access on redemption and require `X-Preview-Grant` to open any asset URL issued for that preview. Test the frontend handoff using a backend fixture client.

**Acceptance checks**

- An authorized Editor can preview a draft on the matching frontend with its draft assets and settings. The public endpoint returns the live revision throughout review.
- Try an expired grant, another brand or locale, a different asset placement, and the asset link without preview context. Confirm access is denied and successful previews use no-store.

## 7. BE-07 — Build the publishing and site settings screens

**Status** Complete for backend admin acceptance. **Requirements** ADM-01–ADM-05, ADM-07–ADM-08. **Depends on** BE-03–BE-06. **Design** Website Pages, Page Editor, Services, Service Editor, Capability Editor, Case Studies, Case Study Editor, and Settings in the [admin mockups](../../designs/admin-dashboard/README.md), plus the publish confirmation and table states.

Complete the scoped page and translation lists, editors, media and demo selection, ordering, review, and publish actions. Expose public site identity and contacts, localized navigation and SEO settings, read-only domain and language configuration, and Owner-only notification recipients. Reuse the shared admin shell and reference patterns.

Use the existing glass-panel shell for scoped content lists and editorial forms. Expose matching-locale page and demo choices in the forms. Check submissions and publication against the displayed revision and show the website and language before approval. Use the fixture API client to verify changes from normal admin URLs.

**Acceptance checks**

- In the admin, add a capability, reorder the list, change Marketing's featured video, edit a Home section, and change localized navigation. Preview and publish the edits, then verify the intended public brand and locale update without a frontend release.
- Check loading, empty, no-results, and failure states and verify publish confirmation identifies the affected site and locale. Test a disallowed direct action and media selection from another brand.

## 8. BE-08 — Receive and validate quote requests

**Status** Complete. **Requirements** SVC-04, INQ-01–INQ-03, API-01. **Depends on** BE-02 and BE-05.

Build the inquiry endpoint and records. Validate contact fields, project location by brand, source path, and live service and capability selections. Store the inquiry, one pending notification job, and the retry key in one transaction. Scope keys by brand and store a normalized payload digest for identical retries.

Normalize and validate the request before looking up its retry key. Use a transaction-scoped PostgreSQL lock for each brand and submission ID so concurrent copies return one confirmation. Apply bounded input validation and a shared per-brand rate limit. Use the local API and fixture requests for acceptance.

**Acceptance checks**

- Save an Automex country-based request and a Pashto Infinity request with an Afghan province or city. Verify origin brand, locale, page, and capability in storage. Invalid location, unavailable selection, or a mismatched capability returns the documented error.
- Send duplicate requests concurrently and retry an accepted request within 24 hours after a simulated timeout. Verify one inquiry and one job with confirmation for the valid retries. A changed payload with the same ID returns 409. A failed transaction leaves no partial inquiry or job.

## 9. BE-09 — Build the inbox, notification jobs, and retention sweep

**Status** Complete for local backend acceptance. **Requirements** ADM-07, INQ-02–INQ-04. **Depends on** BE-08. **Design** [Inquiry inbox](../../designs/admin-dashboard/12-inquiries-inbox.png) · [Inquiry details](../../designs/admin-dashboard/13-inquiry-details.png) · [Assign inquiry](../../designs/admin-dashboard/references/17-assign-inquiry.png)

Add brand and service filters, assignment, notes, and New, In Progress, and Closed statuses. Schedule SMTP delivery to active staff with access for the brand. Retry after 5 minutes, 30 minutes, and 2 hours from the preceding failed attempt. Show failed jobs and allow authorized requeue. Alert the Owner independently of inquiry email. Sweep retention daily and keep minimal deletion records for audit and recovery.

Use a database-backed worker for notifications, a separate operations webhook queue for terminal alerts, and a daily retention command. Keep contact data and descriptions in the inbox. Exercise failure, retry, and alert delivery with local test transports. Hosted SMTP, webhook routing, and scheduler activation remain part of BE-11.

**Acceptance checks**

- An Inquiry Manager can view, assign, and update requests only in assigned brands. A content-only Editor cannot open direct inbox links. Confirm assignment and status history identifies the actor and time.
- Simulate transient and terminal email failures and a brand with no eligible recipient. Verify the inquiry stays visible, attempts follow the schedule, terminal failure alerts the Owner, and an authorized retry requeues the same job. Verify notifications and logs exclude inquiry content and contact details.
- Test a closed inquiry older than 12 months, a recently reclosed inquiry, and an inactive open inquiry. Confirm the first is deleted with linked data, the second is retained, and the third is flagged for Owner review. Verify early Owner deletion and expiration of retry keys after 24 hours.

## 10. BE-10 — Build the scoped admin dashboard

**Status** Complete. **Requirements** ADM-06–ADM-07. **Depends on** BE-07 and BE-09. **Design** [Dashboard](../../designs/admin-dashboard/02-dashboard.png)

Show New inquiries and their unassigned subset, revisions awaiting review, missing translations, live pages per locale, inquiry trends for the past four completed weeks, and the prior comparison period. Add recent activity and items needing attention. Apply brand and role filters to each count, table, chart, and drill-down.

Derive permitted inquiry and content brands independently for the active workspace. Count eight completed Monday-to-Sunday UTC weeks and link cards to lists that use the same role and record filters. Test date boundaries, separate role sets, and the match between each count and its drill-down.

**Acceptance checks**

- Use known counts for the selected brand and two completed four-week windows. Check live and missing translation counts, the date boundaries for charts, and the match between each permitted card and its linked list.
- Switch brands as the Owner and as scoped staff. Verify hidden sections and aggregate counts reveal no restricted inquiries, records, or activity.

## 11. BE-11 — Prepare staging, monitoring, and recovery

**Status** VPS staging backend deployed and verified. Scheduled operations and joint recovery acceptance pending. **Requirements** API-01, OPS-01. **Depends on** BE-01 for provisioning and BE-02–BE-10 for the recovery rehearsal. Coordinate staging handoff with FE-10.

Configure the shared staging backend and admin, private API access, media storage, and scheduled jobs. Document the selected admin hostname, service versions, deployment and recovery procedures, alert channels, and contact ownership in the planned operations runbook. Keep daily encrypted off-server PostgreSQL and media backup pairs for 30 days. Track deleted inquiry IDs separately until applicable snapshots expire. Use compatible migrations during the rollback window and keep the previous backend artifact available.

Prepare configurable reverse proxy and systemd deployment files, structured readiness and job alerts, and an encrypted paired backup and recovery procedure. Rehearse on disposable PostgreSQL databases and media with frontend probes and alert recipients simulated. Preserve the BE-10 backend source as the previous local artifact for the rollback drill. Record the hosted checks separately once the staging target, remote backup storage, and alert contacts are available.

**Acceptance checks**

- Verify private backend readiness and database connectivity. Configure probes for both public domains and simulate backend failures, stalled and terminal notification jobs, and stale backups. Confirm both operations contacts receive alerts and the Owner receives terminal delivery alerts.
- Rehearse backend rollback against the current database using the preceding supported artifact. Verify a newly saved inquiry survives the rollback and the previous API contract still works.
- Restore a matched database and media pair into isolation with scheduled jobs and email disabled. Reapply prior inquiry deletions, verify staff and brand isolation and live media, review pending notifications before enabling delivery, and record the result and recovery time.

### Automex VPS staging deployment

1. **BE-11.1 — Inventory and back up the previous Automex deployment.** Confirm the GitHub `main` commit, live host routing, application owners, exact Docker volumes, and database ownership. Save a restricted server-side backup before staging migrations. Validate the PostgreSQL archive by restoring it into a disposable database. Preserve the portfolio and other companies' routes. **Status** Complete.
2. **BE-11.2 — Prepare and start the staging backend.** Deploy Django/Wagtail for both brands using the [operations runbook](../../operations/RUNBOOK.md). Use PostgreSQL 17 and a dedicated `automex_infinity_db` database and role. Install the reviewed release with the dependency lock in the company's rootless Docker environment. Keep secrets and media outside the release, run migrations, set up the brands and staging Owner, collect static assets, and run deployment checks under staging settings. **Status** Complete.
3. **BE-11.3 — Switch the Automex hosts and verify.** Serve the Wagtail admin via `api.automex.tech` and expose the API and readiness via a private HTTPS listener. Retire the previous frontend route at `automex.tech` until the new frontend is ready. Verify public TLS, staff login, private readiness, two brand scopes, rejection of public API access, and portfolio availability. Retire the verified old application resources once the new route is healthy and keep the requested pre-migration recovery copy restricted to the server. **Status** Complete.
4. **BE-11.4 — Deploy the admin sign-in update from `main`.** Back up the staging database, prepare the reviewed sign-in release and static files, and check the existing migration state. Keep the previous staging image and static files available for rollback. Verify the updated public login, Owner workspace, and private readiness against the same database. **Status** Complete.
5. **BE-11.5 — Redeploy the shared authentication update from `main`.** Back up the staging database, build the reviewed release, and collect its assets separately from the active release. Verify the HTTPS sign-in and password reset screens, the shared stylesheet, and private API readiness. Retain the preceding release for rollback. **Status** Complete.
6. **BE-11.6 — Deploy the circular admin favicons from `main`.** Verify and back up the existing staging release, build the reviewed backend, and collect static assets before switching. Check the HTTPS sign-in and recovery routes, the signed-in Automex and Infinity workspace icons, private API readiness, and the configured SMTP transport. Retain the active release and settings for rollback. [Admin favicon plan](admin-ui-polish.md) **Status** Complete.
7. **BE-11.7 — Deploy the service and capability media backend.** Verify the [BE-05.1](#be-051--prepare-content-and-media-for-the-service-redesign) release, back up staging PostgreSQL and retain the preceding image. Switch the Django/Wagtail service and verify the editor fields, additive private API fields and legacy media behavior for both brands. Check private readiness, HTTPS admin access, and SMTP authentication. **Status** Complete.
8. **BE-11.8 — Deploy the service hero video picker fix.** Back up PostgreSQL and deploy the verified [BE-05.2](#be-052--select-uploaded-videos-for-service-heroes) backend. Check HTTPS admin, private readiness, and the uploaded-video choices and private byte ranges in the hosted service editor. **Status** Complete.
9. **BE-11.9 — Deploy support for featured video uploads.** Back up PostgreSQL and deploy the verified [BE-05.3](#be-053--show-uploads-in-both-service-hero-video-fields) backend. Verify the two pickers on the affected service page, HTTPS admin access, and scoped API readiness. **Status** Complete.
10. **BE-11.10 — Deploy direct publishing and permanent deletion.** Applies [AUI-26 and AUI-27](admin-ui-polish.md) for both brands. Verify the pre-migration PostgreSQL archive, apply the additive migration, and check authenticated publishing and deletion controls, private API scopes, and compatibility with the existing frontends. **Status** Complete. See the [deployment record](../../progress/backend/v1-development.md#2026-12-02--be-1110--direct-publishing-and-deletion-backend-deployed).
11. **BE-11.11 — Deploy the Media Library update.** Applies [AUI-28 and AUI-29](admin-ui-polish.md) for both brands under [ADM-09 and ADM-10](../../requirements/WEBSITE-REQUIREMENTS.md). Verify the backup, migration state, authenticated title edit and deletion confirmation screens, and both public sites. **Status** Complete. See the [deployment record](../../progress/backend/v1-development.md#2026-12-02--be-1111--media-library-update-deployed).
12. **BE-11.12 — Align the backend artifact with the shared layout release.** Verify the existing backend tree matches the release source, preserve a verified database archive and prior image, and check private readiness, authenticated Wagtail and the preceding frontends. **Status** Complete. [Deployment record](../../progress/backend/v1-development.md#2026-12-02--be-1112--backend-aligned-with-the-shared-layout-release)

## 12. BE-12 — Complete joint staging and launch acceptance

**Status** Local fixture rehearsal passed. Joint staging sign-off pending. **Requirements** §6–§7, OPS-01. **Depends on** BE-02–BE-11 and both staging frontend candidates from FE-10. Run the joint checks alongside FE-11.

Use staging data to verify the complete admin-to-public flow. Confirm the public catalog, especially Cybersecurity, client permissions and claims, and marketing media before publishing real content. Confirm public contacts, localized privacy wording, the admin hostname, notification recipients, and primary and backup operations contacts before launch.

Run a local synthetic pass across Wagtail publication, the API consumer contract, scoped media, Pashto quote and duplicate handling, and the Owner notification route. Reference the local backend rollback and restore record from BE-11. Leave frontend deployments, Owner content and contact confirmations, and joint staging acceptance pending.

**Acceptance checks**

- From the admin, publish the Marketing featured video and the approved SEO and Video Marketing demos. Verify both frontends on the intended locales. Unpublish one capability and verify the public page and previously copied media URLs are revoked only where intended.
- Submit a quote from the Infinity Pashto capability page and verify its source, locale, service, and capability in the inbox. Repeat the submission, check failure alerts and role boundaries, and verify a frontend credential cannot submit for the other brand.
- Validate both sites against the restored and rolled-back backend in staging. Verify independent frontend rollbacks with FE-10 evidence. Record audit evidence, acceptance results, remaining launch blockers, and Owner confirmations before marking v1 ready.
