# v1 backend and admin development progress

[Development plan](../../plans/backend/v1-development.md)

## 2026-11-30 · BE-01 · Complete

- Implemented the shared Django project, Wagtail admin, PostgreSQL settings, environment example, runtime dependency lock, health and readiness checks, and [local setup](../../backend/README.md). Installed and verified Python 3.13.18, Django 5.2.19, Wagtail 7.4.4, psycopg 3.3.9, and Gunicorn 26.2.0.
- Connected with the project owner's `.env` credentials. PostgreSQL 17.5 on `127.0.0.1:5432` initially had no matching database. Created the named `automex_infinity_db`, confirmed it had zero tables, applied Django and Wagtail migrations, and passed `migrate --check`. `manage.py check` passed. A running loopback server returned 200 for health, PostgreSQL readiness, and the Wagtail login page.
- Added [43 request and response fixtures and shared TypeScript types](../../packages/api-contract/README.md) for FE-01. Three fixture tests and the strict TypeScript check passed. Examples cover Automex English and Infinity Dari, Pashto, and English, including redirects, missing content, media, previews, quote preselection, and inquiry errors.
- Production settings passed Django's deployment checks apart from the two HSTS policy warnings for subdomain coverage and preload. Those settings depend on the confirmed hostname and hosting policy. Hosted deployment and live frontend validation remain pending.

## 2026-11-30 · BE-02 · Complete

- Added the [brand registry and Wagtail site bootstrap](../../backend/brands/management/commands/setup_brands.py), per-brand staff roles and audit events, runtime bearer credential scoping, and [the branded admin shell](../../backend/templates/workspace/base.html). Automex allows English. Infinity allows Dari, Pashto, and English and defaults to Dari.
- Passed five PostgreSQL integration tests for site and locale trees, credential binding, all four roles and combined assignments, the All brands workspace, forbidden direct routes, self-service account access, and Owner role changes and audit history. The three contract fixture tests also passed.
- Applied the brand migration to `automex_infinity_db`, ran `setup_brands` twice successfully, passed `migrate --check`, and reran the HTTP health, readiness, and login smoke checks. The development database has brand trees but no Owner account provisioned by this step. Follow the [local setup](../../backend/README.md) to create the initial Owner. Live site payloads are scheduled for BE-05.

## 2026-11-30 · BE-03 · Complete

- Added [content and public settings models](../../backend/content/models.py), [the six catalog keys](../../backend/content/catalog.py), scoped page trees and translations, revisioned capability ordering, and the [review workflow](../../backend/content/publishing.py). Public records keep their live version during draft and review.
- Passed all 13 tests on PostgreSQL, including publishing all six synthetic catalog entries under both brands, linking representative Infinity translations, keeping the live copy and order during review, rejecting an Editor approval, returning and restoring revisions, validating brand and locale on navigation settings, and retaining independent publication across brands and locales. Recorded actor and time in review events. A scoped Publisher can publish and unpublish within their brand.
- Applied the content migration to the named local database. Both `migrate --check` and `makemigrations --check --dry-run` passed. Catalog records used for acceptance were synthetic and confined to the test database. Media placement, API serialization, and editorial admin screens follow in BE-04 through BE-07.

## 2026-11-30 · BE-04 · Complete for local backend acceptance

- Added [private media and revisioned demo placement](../../backend/content/media.py), brand-scoped uploads, image renditions, caption tracks and posters, and a [scoped delivery endpoint](../../backend/api/v1/media.py). Applied the media schema migration to `automex_infinity_db`.
- All 16 PostgreSQL tests passed. Synthetic acceptance verified a 1280-pixel WebP rendition, an H.264 MP4 byte range and HTTP 206, blocked draft and cross-scope access, and rejected publication with missing alt text, speech captions, or client permission. Removing a live placement revoked its video, caption, and poster while a separate placement stayed available until its parent was unpublished.
- Verified the Django-to-Nginx handoff response and added the [internal Nginx location](../../backend/deploy/nginx-private-media.conf). The hosted proxy and playback through the public sites remain pending. Fixed the test storage override and removed the synthetic files from the first test run. The passing rerun verified that the test writes landed in temporary storage.

## 2026-11-30 · BE-05 · Complete

- Added the live [page, site settings, and sitemap API](../../backend/api/v1/content.py) and [scoped URL aliases](../../backend/content/routes.py). Applied the alias migration to the local project database and passed `migrate --check`.
- Passed six checks, covering the nine page variants against the contract fixture shapes, correct nullable fields and errors, sanitized HTML, Unicode Dari paths, brand and locale isolation, successive slug changes with one-hop redirects, alias reservation, reclaiming an original path, and 404 responses once its target is hidden. Fixed a draft route conflict found in the first run by enforcing alias reservations at draft creation and edit.
- Verified that an Infinity locale’s Work route, Home feature, navigation, alternates, and sitemap follow the first and last live case study. Confirmed pending Home and settings revisions left the live API unchanged until approval. Frontend rendering remains pending.

## 2026-11-30 · BE-06 · Complete for backend fixture acceptance

- Added [five-minute preview grants](../../backend/content/previews.py), the Wagtail preview handoff, and the [draft preview endpoint](../../backend/api/v1/preview.py). Grants bind the staff member, scoped page and exact revisions. Draft asset URLs use the same grant context. Applied the preview migration to the local database and passed `migrate --check`.
- Passed seven media, preview, and contract checks. The fixture client exercised grant issuance by an Editor, draft page and settings retrieval, exact revisions after a newer draft, private media, expiry, `no-store`, invalid brand and locale, a different placement, and an asset request with no grant. The public API continued to serve the original live data. Opening the handoff in the live sites remains pending.

## 2026-11-30 · BE-07 · Complete for backend admin acceptance

- Added [Wagtail editorial screens](../../backend/content/admin_views.py) for pages, services, translations, case studies, work demos, media, and reviewed site settings. Added Owner-only notification recipient configuration and case study publication permission. Applied both schema migrations and passed `migrate --check`.
- Ten PostgreSQL tests passed, including adding and ordering a capability from the admin, choosing a replacement Marketing video, draft previews, Home and navigation edits, and confirmation of the affected hostname and language. The fixture client verified the public updates after approval. Direct cross-brand actions and media choices were rejected. Recipient choices were limited to active staff with inquiry access.
- Checked empty, no-results, and failure responses through the admin routes. Checked the loading and page-restoration behavior of the static script in a DOM fixture and passed Node syntax validation. Public frontend rendering remains pending.

## 2026-11-30 · BE-08 · Complete

- Added [quote validation and intake](../../backend/inquiries/intake.py) and the versioned [inquiry endpoint](../../backend/api/v1/inquiries.py). The transaction saves the inquiry, receipt, and one pending notification. Applied the inquiry migration to `automex_infinity_db` and passed `migrate --check`.
- Passed seven PostgreSQL and fixture tests. Verified Automex country and Pashto Infinity city/locale/source/capability storage, invalid location and selection, wrong credential locale, a changed retry returning 409, an exact retry after unpublication, rate limiting with `Retry-After`, and no partial records on forced job-creation failure. Four concurrent submissions returned one 201 and three 200 responses with one saved inquiry, receipt, and job.
- The backend enforces bounded inputs and a database-backed per-brand rate limit. The frontend form, visitor-side spam controls, and localized confirmation remain pending.

## 2026-11-30 · BE-09 · Complete for local backend acceptance

- Added the [brand-scoped inbox](../../backend/inquiries/admin_views.py) and [inquiry workflow](../../backend/inquiries/workflow.py), including scoped assignments, status changes, notes, retry, and Owner deletion. Applied the lifecycle migration and passed `migrate --check` and `manage.py check`.
- Nine PostgreSQL tests passed. They exercised role and assignment restrictions, actor and time, staff role revocation, scheduled retries after 5 minutes, 30 minutes, and 2 hours, terminal and no-recipient failures, independent operations alerts through a test transport, and manual requeue of the same job. Email and alert tests confirmed that visitor contact data and messages stayed out of those channels.
- Verified that retention uses the latest closure, flags inactive open inquiries, expires retry receipts, and removes linked notes and delivery data while retaining a minimal deletion audit. The retention and delivery checks used disposable records. Hosted SMTP, operations alert destinations, and scheduling remain pending.

## 2026-11-30 · BE-10 · Complete

- Implemented the [scoped dashboard](../../backend/brands/dashboard.py) and [Wagtail dashboard view](../../backend/templates/workspace/home.html) using the existing admin shell. Added current and unassigned New inquiries, exact revision review counts, missing translations, live pages per locale, eight completed UTC weeks of inquiry totals, recent publishing and inquiries, and actionable items.
- Passed 11 PostgreSQL integration and regression tests. Verified the Monday UTC cutoffs, current and prior totals, translated pages under publication rules, exact matching drill-down lists, Owner brand switching, and staff with different roles for each brand. Restricted records and aggregate counts stayed out of unauthorized Dashboard and direct drill-down responses. `manage.py check` passed. No schema changes were required.

## 2026-11-30 · BE-11 · Local rehearsal passed, hosted acceptance pending

- Added the [operations runbook](../../operations/RUNBOOK.md), [staging and scheduler configuration](../../backend/deploy), and commands for monitoring, encrypted PostgreSQL and media pairs, independent inquiry deletion journals, and isolated recovery.
- Gunicorn with staging settings returned HTTP 200 for private loopback readiness backed by PostgreSQL 17.5. Six operations and inquiry workflow tests passed. They simulated readiness and public probe outages, stalled and terminal jobs, stale backups, and Owner alert delivery through a fixture transport. Both public dynamic URLs and actual contact delivery remain pending.
- Rehearsed rollback with the locally archived BE-10 artifact against the current disposable database and checked that both accepted inquiries and both jobs survived. The previous page contract and readiness worked. The local artifact SHA-256 was `a7cd663b83a28d1115432f4797e6506a2cfe0bce49a75b8873811559dde09f75`.
- Restored an encrypted pair with later deletions reapplied. Verified both brands’ public payloads and byte-range media, denied cross-brand media and editor access, carried the deletion record forward, and reviewed one pending notification. Recovery settings blocked job execution and retention. The final local restore and verification took 8.68 seconds. Both rehearsal databases were disposable.
- Hosted staging still needs a target and admin hostname, a private network and proxy, off-server backup and journal mounts, and Owner and operations contact destinations. Nginx and systemd files were prepared for the Linux target. They were not loaded on the local macOS host. The deletion journal requires reconciliation of the interval after its latest export before any recovered inbox can reopen.
- Verified settings for dummy email by default, staging SMTP opt-in with a configured relay and sender, and dummy email under recovery settings even when staging SMTP is enabled.

## 2026-11-30 · BE-11.1 · Existing deployment inventoried and backed up

- Verified that the GitHub `main` branch pointed to `7d3735da4d5f0633737228cfd709beb2eaed8fce`. Identified the live Automex frontend, backend, rootless application volumes, private Nginx configuration, and separate PostgreSQL 14 service.
- Stored a restricted PostgreSQL 15 dump on the VPS before staging migrations. Verified its checksum, restored it successfully in a disposable isolated PostgreSQL instance, and matched the 128 public tables with the live database. The new release uses a fresh database.

## 2026-11-30 · BE-11.2 · Staging backend healthy on the VPS

- Deployed the reviewed release with Python 3.13.18 and PostgreSQL 17.12 in Automex's rootless Docker daemon. Created `automex_infinity_db` with a dedicated application role. The app and database use Unix sockets without TCP ports. Secrets and the private TLS key are in owner-readable files outside the release.
- Verified the migration state, `setup_brands`, 105 collected static files, the staging Owner bootstrap, and the enabled user service. Django's deployment check reported two HSTS policy warnings for subdomain coverage and preload, with no errors.
- Verified Nginx 1.18.0 and OpenSSL 3.0.2 on the host. The private HTTPS readiness route returned 200. Scoped site requests returned 200 for Automex English and Infinity Dari, Pashto and English. The proxy returned 401 for missing credentials, 403 for an Automex credential requesting Dari, and 404 for direct private media and private listener admin requests.

## 2026-11-30 · BE-11.3 · Public admin cut over and previous apps retired

- Cut over `https://api.automex.tech/admin/` to the shared staging backend. Verified the public certificate, Owner sign-in, both brand choices, and the login stylesheet. Public requests to readiness, API, and direct private media returned 404. `automex.tech` serves HTTP 503 pending the new frontend, and `hakim.automex.tech` returned 200.
- Captured the old PostgreSQL 15 database again after stopping its writers and confirmed a second isolated restore with 128 public tables. Verified checksums for the source, media, runtime image, Redis and configuration recovery material under the restricted `~/backups/automation-excellence-premigration` directory. The separate PostgreSQL 14 service and volume were deleted at the owner's direction without creating a backup. The pre-existing protected shared VPS migration snapshot remains under its retention policy.
- Removed both old application trees, Compose services and project resources, PM2 frontend entry, legacy startup units, and dedicated Nginx configuration, cache and logs. Used the documented administrator account for files owned by the host. Verified that the old service ports are closed and the portfolio process remains online.
- Restarted the staging user service and verified that both containers reached healthy status. Django connected to `automex_infinity_db` as `automex_infinity_app` over the local database socket. Certificate-verified private readiness returned 200 again. Scheduled backups, monitoring and inquiry delivery await their destinations, contacts and staging relay. Live frontend integration and the paired recovery drill remain pending.

## 2026-11-30 · BE-11.4 · Updated admin sign-in release deployed

- Deployed `fe207475dfa36f6f99b44a7343740bf30e47945a` after it became the latest backend commit on GitHub `main`. Preserved the preceding staging image and release files for rollback. Took a restricted `automex_infinity_db` dump and verified its checksum and archive catalog. The migration check found no pending migrations.
- Collected 105 static files. Verified that the updated stylesheet served over HTTPS matches the deployed artifact, that the updated login signs the Owner into the two-brand workspace, and that the public API and readiness paths return 404. Private HTTPS readiness returned 200 using the current database.

## 2026-11-30 · BE-11.5 · Shared authentication update deployed

- Deployed GitHub `main` revision `4a0662d661145366be7c96851b607d6a2f6a5092` and retained the preceding staging image and static assets for rollback. Saved a restricted PostgreSQL dump on the VPS and validated its checksum, archive catalog, and full contents. The migration check found no pending migrations. Collected 105 static files. The deployment check reported the two existing HSTS policy warnings with no errors.
- Verified HTTPS sign-in and the branded password reset page, the deployed `auth.css` file, and sign-in with the existing Owner account in the two-brand workspace. Public API and readiness returned 404. Private HTTPS readiness and authenticated API checks passed for both brands, including rejection of missing credentials and an out-of-scope locale. Hosted password-reset email delivery remains pending the SMTP setup.

## 2026-11-30 · BE-11.6 · Circular admin favicons deployed to staging

- Verified GitHub `main` at `61456e133d73c6e0c0a0413d8eedb7dbe15e9806` and deployed that backend release. Saved a restricted PostgreSQL dump on the VPS and validated its checksum, catalog and full archive. The migration check found no pending migrations. Collected 108 static files. The prior release and its settings remain available for rollback. Django reported the two existing HSTS policy warnings and no deployment errors.
- Checked [the favicon partial](../../backend/templates/workspace/favicon.html) through the hosted HTTPS sign-in and password-reset pages and an Owner session that switched from Automex to Infinity. All three served ICO files matched the release. Private HTTPS readiness and both authenticated brand scopes passed, and the public API and probe paths returned 404. The staged SMTP connection authenticated to Hostinger over STARTTLS without sending a message.

## 2026-11-30 · BE-12 · Local fixture rehearsal passed, joint staging sign-off pending

- Ran the [launch rehearsal test](../../backend/tests/test_launch_rehearsal.py) from Wagtail uploads and revision approval through Automex English and Infinity Pashto API reads. Verified the Marketing featured video, SEO image demo, and Video Marketing demo with authorized byte ranges. Unpublishing Infinity’s SEO page revoked its page and previously copied media URL while the Automex equivalents remained available.
- Submitted the Pashto quote fixture, verified its scope, source, and selections in the inquiry, confirmed a retry returned the original result with one stored inquiry and notification job, and checked the Inbox and independent Owner alert using test transports. A Publisher without inquiry access and a credential from the other brand were denied.
- The full backend suite passed **35 tests** on a fresh disposable PostgreSQL database. `manage.py check`, `migrate --check`, and `makemigrations --check --dry-run` passed against the local project configuration. BE-11 records the local rollback and restore rehearsal.
- Live frontend integration, independent frontend rollbacks, and joint verification against the hosted rollback and recovery artifacts remain pending. Launch also needs Owner confirmation of the public catalog, Cybersecurity offerings, client permissions, claims and media, contact details, localized privacy wording, admin hostname, notification recipients, and operations contacts. Fixture content was confined to test data.

## 2026-11-30 · BE-01.1 · Local PostgreSQL connectivity restored

- The private development configuration required `verify-full` against loopback PostgreSQL, which does not offer TLS. Removed that one override so the local connection uses the default `prefer` mode. The private file remains Git-ignored and owner-readable only. Documented the local configuration in the [backend setup guide](../../backend/README.md#local-setup).
- `manage.py migrate --check` found no pending migrations and `manage.py check` passed. The development server started on port 8000. PostgreSQL readiness and the Wagtail sign-in page both returned HTTP 200.

## 2026-12-01 · BE-05.1 · Service redesign backend ready for deployment

- Added optional image or video heroes to the service and capability editors and a separate capability placement for media on the parent service. Capability sections receive the sanitized description and one approved media asset in the existing editorial order. The detail page keeps the full demo gallery. Legacy featured videos and gallery media supply fallback values through the additive [API contract](../../packages/api-contract/FRONTEND-INTEGRATION.md#page-envelope-and-content-variants).
- Verified with `manage.py check`, `manage.py makemigrations --check --dry-run`, and all 51 backend tests on disposable PostgreSQL 14. The new workspace-to-API test covered saving and publishing the new selections, draft and locale isolation, sanitized content, fallback media, byte ranges, and independent revocation. Both Astro apps passed `npm run build` and `npm run check` on Node 24. Checked fixture JSON and changed documentation links.
- The [backend plan](../../plans/backend/v1-development.md#be-051--prepare-content-and-media-for-the-service-redesign) is ready for Owner deployment. The placements use the existing revisioned JSON field, so this change adds no migration. The public UI handoff remains scheduled under [FE-05.3](../../plans/frontend/v1-development.md#fe-053--redesign-service-and-capability-pages).

## 2026-12-01 · BE-11.7 · Service and capability media backend deployed

- Deployed the backend from GitHub `main` commit `cb7c08bd8e0e15b122b180ebf2eed1f74f0d35d1` to VPS staging. Verified the restricted PostgreSQL archive and checksum, confirmed there were no pending migrations, and collected 108 static files. Retained the preceding backend release and settings for rollback. Django reported the two existing HSTS policy warnings and no errors.
- Verified the new service and capability editor fields in an authenticated session for each brand. The live private API returned the additive media and capability fields alongside the existing fields for Automex English and Infinity Dari, Pashto, and English. Authorized media byte ranges returned HTTP 206 in all four combinations. Private readiness and HTTPS admin access returned 200, anonymous and out-of-scope API requests were rejected, and Hostinger SMTP authenticated.
- Ran the redesign media and independent revocation regressions on a disposable local PostgreSQL cluster. Both passed. The release switched the shared Django/Wagtail web container. The public frontend release remains a separate step.

## 2026-12-02 · BE-05.2 · Service hero video picker ready for deployment

- Confirmed that the two recent Automex MP4 uploads were in the brand’s private Media Library at 5.2 MB and 7.8 MB. Neither was attached to a Work Demo. The larger MP4 stores its playback index at the end. During the server check, private readiness responded in about 30 ms and the service editor rendered in about 166 ms. No Gunicorn timeouts or system resource bottleneck were observed.
- Updated the [service hero picker](../../plans/backend/v1-development.md#be-052--select-uploaded-videos-for-service-heroes) to show the brand’s uploaded videos and link a Work Demo draft in the service locale when saved. Existing live media stays available during review. Chrome confirmed that selecting the video made zero video requests until Play, and that closing the picker cleared playback and applied the choice.
- Ran `manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py test --noinput` on disposable PostgreSQL 14, and `node --check` on the picker. All 52 backend tests passed, including the new workspace regression for scope, stale-save rollback, publication, and HTTP 206 video delivery. The backend change needs no migration.

## 2026-12-02 · BE-11.8 · Service hero video picker deployed

- Deployed the shared Django/Wagtail backend from `7a535d040aa153989644fa603a28f8bc39388e24` and retained `cb7c08bd8e0e15b122b180ebf2eed1f74f0d35d1` for rollback. Verified the restricted server-side PostgreSQL archive `automex_infinity_db-before-hero-20261202T072716Z.dump` by decoding it and checking its SHA-256 checksum. Checked migration state, collected static assets, and ran Django’s deployment checks. The two existing HSTS policy warnings were reported.
- The first cutover rolled back when DNS resolution inside the isolated container prevented the authenticated verification step. Retried that check from the VPS host with a temporary session and verified the public HTTPS admin, both brand editors, Automex’s uploaded video choices, and the published picker script. The scoped private API passed for Automex English and Infinity Dari, Pashto, and English. Anonymous private requests returned 401 and public API requests returned 404.
- Authenticated service editor response headers arrived in 97–167 ms from the VPS. Both uploaded clips returned HTTP 206 and the expected MP4 bytes in 15–18 ms. The larger clip is a 10-second 1080p H.264 video at 6.2 Mb/s, with the index at the end of the file. Hosted verification used read-only editorial requests. The release changed the backend web service.

## 2026-12-02 · BE-05.3 · Featured video upload fix ready for deployment

- Reproduced the reported gap on Automex’s Website & Web Services editor. **Featured video** showed existing Work Demos and omitted both uploads. **Hero media** included the uploads after the Work Demos. Both fields now list the brand’s uploaded videos before Work Demos. The form reuses a single locale-scoped draft when the same upload is chosen in both fields.
- Ran `manage.py check`, `manage.py makemigrations --check --dry-run`, and all 52 backend tests on disposable PostgreSQL 14. The workspace regression verifies both selectors, first position for uploaded video choices, brand scope, one draft for two placements, stale-save protection, the Work Demo link, review gating, published featured video fallback, and private byte ranges.

## 2026-12-02 · BE-11.9 · Featured video upload fix deployed

- Deployed the Django/Wagtail backend at `10856c6d164ee4d29a440f894e817ebd674b41c4`, retaining `7a535d040aa153989644fa603a28f8bc39388e24` for rollback. Decoded and verified the checksum of the restricted server-side archive `automex_infinity_db-before-featured-20261202T073945Z.dump`. Checked migration state, collected 108 static files, and ran Django’s deployment checks. The two existing HSTS policy warnings were reported.
- Opened both picker dialogs in Chrome on the [reported Automex service editor](https://api.automex.tech/admin/workspace/edit/page/13/). Both uploads appeared as the first media choices, ahead of Work Demos. The Infinity editor excluded the Automex assets. Both MP4 range requests returned 206. HTTPS admin and private API readiness passed for Automex English and Infinity Dari, Pashto, and English. Hosted verification used read-only editorial requests.

## 2026-12-02 · BE-05.4 · Case study gallery local verification

- The [case study page API](../../packages/api-contract/FRONTEND-INTEGRATION.md#page-envelope-and-content-variants) now places the published cover before the ordered gallery media. The cover uses the same scoped URL as the Work card. The [change](../../plans/backend/v1-development.md#be-054--include-case-study-covers-in-gallery-media) preserves the existing payload shape and needs no migration.
- `manage.py makemigrations --check --dry-run` and `manage.py test tests --noinput` passed with all 53 tests on disposable PostgreSQL 17. The gallery regression verified a visible cover, a video range, the video poster and caption track, and independent image revocation when the cover is unpublished.

## 2026-12-02 · BE-05.4 · Case study gallery API deployed

- Released `d1eb5ada1681b929f24dbd788f6c829609b002ce` to the shared VPS backend. Verified the pre-release PostgreSQL archive `automex_infinity_db-before-case-gallery-20261202T091154Z.dump` with `pg_restore --file=/dev/null` and SHA-256. `migrate --check` found no pending migrations. Collected 108 static files. Django reported two existing HSTS policy warnings.
- The first two cutovers rolled back to `10856c6d164ee4d29a440f894e817ebd674b41c4` after the verification treated Django’s HTTPS redirect and Nginx media handoff as errors. The final cutover passed private HTTPS readiness, public Wagtail sign-in, and authenticated API checks for all eight live case study routes. Each returned a cover and two videos. The [public frontend checks](../frontend/v1-development.md#2026-12-02--fe-061--case-study-galleries-live-on-both-sites) verified byte-range delivery and cross-brand rejection through Nginx and Astro.

## 2026-12-02 · BE-11.10 · Direct publishing and deletion backend deployed

- Deployed `e4a2fed415f37b09256a69a1e45ceb16cb492c01`. Before applying `content.0007_content_deletion`, decoded the restricted server-side PostgreSQL archive `automex_infinity_db-before-e4a2fed415f37b09256a69a1e45ceb16cb492c01-20261202T115056Z.dump` with `pg_restore` and verified its SHA-256 checksum. Confirmed no pending migrations after applying it, collected 108 static files, and retained `d1eb5ada1681b929f24dbd788f6c829609b002ce` for rollback. Django reported the two existing HSTS policy warnings.
- All 56 backend tests passed on disposable PostgreSQL 14. Hosted checks passed for public Wagtail HTTPS sign-in, authenticated editor publishing controls and deletion confirmation for both brands, and private readiness and published page reads for all four brand and locale scopes. Hosted editorial checks were read-only.
- Verified the previous versions of both frontends against the updated backend before switching their releases. See [FE-10.3](../frontend/v1-development.md#fe-103--deploy-the-marketing-and-capability-layouts).

## 2026-12-02 · BE-11.11 · Media Library update deployed

- Deployed the shared backend at `8a0a5a0cefd41cb247e1dc2b8c2d0e9a0567b7dd` and retained `e4a2fed415f37b09256a69a1e45ceb16cb492c01` for rollback. Verified the restricted PostgreSQL archive `automex_infinity_db-before-8a0a5a0cefd41cb247e1dc2b8c2d0e9a0567b7dd-20261202T121018Z.dump` with `pg_restore` and SHA-256. No migrations were pending. Collected 108 static files. Django reported the two existing HSTS policy warnings.
- All 58 backend tests passed on disposable PostgreSQL 14. The hosted Media Library, title editor, and automatic unlinking confirmation rendered over authenticated HTTPS in both brand workspaces. Hosted verification used read-only requests. Private readiness and API access passed for all four brand and locale scopes.
- Both deployed frontends passed HTTPS checks across the four locales, including published image and MP4 byte ranges and cross-brand media rejection. Their source and dependency inputs matched the preceding release, so the deployed frontend artifacts stayed at `e4a2fed415f37b09256a69a1e45ceb16cb492c01`.

## 2026-12-02 · BE-11.12 · Backend aligned with the shared layout release

- Deployed the shared backend at `0b7a96037a18ed858e2f3701a175e6683e79128b`. Its backend source matched `8a0a5a0cefd41cb247e1dc2b8c2d0e9a0567b7dd`, which remains available for rollback. Verified the restricted PostgreSQL archive `automex_infinity_db-before-0b7a96037a18ed858e2f3701a175e6683e79128b-20261202T140023Z.dump` with `pg_restore` and SHA-256. No migrations were pending. Collected 108 static files. Django reported the two existing HSTS policy warnings.
- Verified private readiness, authenticated API reads in the four scopes, HTTPS Wagtail login, and the Media Library, title editor, and delete confirmation in both brands. Both preceding frontends passed compatibility and private media delivery checks before the [frontend cutover](../frontend/v1-development.md#fe-104--release-shared-service-and-capability-layouts).

## 2026-12-03 · BE-05.5 · Published supporting images for Work cards

- Shared Home and Work card responses include the first two distinct published gallery images after excluding the cover file. The pair uses the existing scoped media references in editorial order. Incomplete pairs return an empty list. [Backend plan](../../plans/backend/v1-development.md#be-055--expose-published-images-for-layered-work-cards) · [Frontend integration](../frontend/v1-development.md#2026-12-03--fe-063--published-work-images-and-illustration-fallback)
- All 13 tests passed for `manage.py test tests.test_media tests.test_live_api --noinput` with a disposable local PostgreSQL 14 cluster. The regression test exercised the real Pashto Home and Work responses, a repeated cover and gallery image, video exclusion, draft visibility, file delivery, wrong-locale rejection and gallery demo unpublication.
