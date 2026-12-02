# Shared Wagtail admin UI polish progress

[Admin UI polish plan](../../plans/backend/admin-ui-polish.md)

## 2026-11-30 · AUI-01 · Complete, awaiting review

- Updated the [Wagtail sign-in template](../../backend/templates/wagtailadmin/login.html) and added [sign-in styles](../../backend/static/workspace/auth.css) for the centered glass panel, blue ribbons, both wordmarks, Space Grotesk heading, and Inter interface. Used an English language indicator and labeled the identifier “Email address or username” to cover both staff and Owner accounts.
- Reviewed the live local `/admin/login/` render against the 1440 × 960 design. The desktop panel is 436 px wide and centered on both axes. Chromium checks passed at 1440 × 960, 390 × 844, and 320 × 568. Both mobile layouts fit without horizontal scrolling and provide 44 px input and button heights. Checked the visible focus ring, tab order, required and invalid credential errors, retained identifier, cleared password, and navigation to Wagtail’s reset page at each width. Confirmed field errors are linked to the affected inputs and a synthetic Owner sign-in reaches the requested Account page.
- The [backend suite](../../backend/tests/test_brands.py) passed all 36 tests on disposable PostgreSQL. The sign-in regression check exercised field errors, the credentials alert, the Account return path, and denial of the other brand’s settings for a scoped Editor. Django reported no system check issues.
- Review the [desktop render](admin-ui-polish/01-sign-in-desktop.png), [mobile render](admin-ui-polish/01-sign-in-mobile.png), [keyboard focus](admin-ui-polish/01-sign-in-keyboard.png), and [invalid sign-in](admin-ui-polish/01-sign-in-validation.png). AUI-02 remains pending sign-in review.

## 2026-11-30 · AUI-02 · Complete, awaiting review

- Polished the [authenticated shell](../../backend/templates/workspace/base.html) and [dashboard](../../backend/templates/workspace/home.html) against the dashboard and brand selector mockups. Added the glass metric cards, charts, activity lists, and responsive sidebar. The brand selector posts to the existing workspace endpoint. New page opens the permitted brand’s default-locale creation form, with a brand choice when the user can edit both. Settings and Account use their existing routes.
- The [trend chart](../../backend/templates/workspace/dashboard_trend.html) plots the existing four completed UTC weeks and their prior period. The accessible weekly table exposes the exact dates and values. The brand chart and dashboard links use the same scoped data as the existing drill-downs. The desktop and mobile review screens use synthetic records from a disposable database.
- Chromium checks passed at 1440 × 1100, 390 × 844, and 320 × 568. Verified keyboard focus and skip navigation, opening and dismissing the desktop brand selector, opening and dismissing the mobile navigation, keyboard scrolling in mobile tables, Owner brand switching and Automex’s red primary action, and the Account, Settings, and Add page routes. A mixed-role staff session showed only its permitted metrics and drill-downs. An Automex-only Editor saw a single workspace and editorial controls. The desktop sign-in render matched its previous screenshot pixel for pixel after moving the ribbon styles into a shared file.
- All 36 backend tests passed on disposable PostgreSQL. The [dashboard regression checks](../../backend/tests/test_dashboard.py) verify both rendered trend series, scoped New page destinations, and protected drill-downs. Django reported no system check issues, and `node --check` passed for the navigation script.
- Review the [desktop dashboard](admin-ui-polish/02-dashboard-desktop.png), [brand selector](admin-ui-polish/02-dashboard-brand-selector.png), and [full mobile dashboard](admin-ui-polish/02-dashboard-mobile-full.png). The Website Pages and editor polish is pending dashboard review.

## 2026-11-30 · AUI-03.1 · Complete, awaiting review

- Matched the Website Pages mockup in the [list template](../../backend/templates/workspace/website_pages.html) and [responsive stylesheet](../../backend/static/workspace/website-pages.css). Added the four views, combined search and filters, 20-record pagination, page types and revision dates, and loading, empty, no-results, and load-error states. The mobile list stacks each record so its status, language, and action stay visible.
- The [scoped list data](../../backend/content/website_pages.py) uses published default-language pages to identify missing translations. Create translation prefills the source and matching parent in the existing creation form. Existing drafts open for editing. The list shows when a parent needs translation first or a fixed page already exists without a translation link. Duplicate attempts return a form error.
- Chromium checks passed at 1440 × 960, 390 × 844, and 320 × 568. Verified keyboard focus and tabs, combined filters, the loading display with navigation paused and its reset, the no-results and clear-filters flow, accessible control labels, mixed-direction page titles, and the Add page, Edit, and prefilled translation destinations. Verified Automex-only access and filter submission with JavaScript disabled.
- All 38 backend tests passed on disposable PostgreSQL. The four [editorial tests](../../backend/tests/test_editorial_admin.py) also passed on the final markup, covering an empty site, a simulated HTTP 503, filtered pagination, role boundaries, and a translation moving from missing through draft, review, and publication. `node --check` passed. Review captures use synthetic records.
- Review the [desktop list](admin-ui-polish/03-website-pages-desktop.png), [mobile list](admin-ui-polish/03-website-pages-mobile-full.png), [loading state](admin-ui-polish/03-website-pages-loading.png), and [no-results state](admin-ui-polish/03-website-pages-no-results.png). AUI-03.2, the Website Page Editor, is pending review of the list.

## 2026-11-30 · AUI-03.1a · Complete

- Updated the shared [creation template](../../backend/templates/workspace/editor_create.html) for pages, translations, work demos, and uploads. Reused the [form controls and layout](../../backend/static/workspace/forms.css), Django field rendering, error summary, and form actions. Extracted the common glass panels from Website Pages and Dashboard. Add page keeps the scope visible and shows the slug and service only for applicable page types with JavaScript. Server validation rejects an incompatible parent and requires a service for service and capability pages.
- Verified the Automex English route from the user’s screenshot, a linked Pashto draft translation, a demo draft, and a multipart media upload with Chromium and disposable PostgreSQL. Checked Cancel, contextual fields, error focus, retained data, the active sidebar item, and 1440, 390, and 320 px layouts. All 39 backend tests passed.
- Review the [desktop form](admin-ui-polish/03-add-page-desktop.png), [mobile form](admin-ui-polish/03-add-page-mobile.png), [Pashto translation](admin-ui-polish/03-create-translation-mobile.png), and [validation errors](admin-ui-polish/03-add-page-validation.png). Continue through the remaining mockups in one pass as requested.

## 2026-11-30 · AUI-03.2 · Complete

- Updated the shared [editor](../../backend/templates/workspace/editor_form.html) to use the same field and error rendering as creation, with separate content, Home sections, search preview, publishing, translation links, and revision history. The [publication confirmation](../../backend/templates/workspace/editor_confirm.html) uses the existing approval route with a keyboard-accessible dialog that identifies the domain and content language.
- Verified at 1440, 390, and 320 px using disposable data. Edited and saved Home fields, opened the preview handoff, submitted the exact revision for review, dismissed the confirmation with Escape, and published through the dialog. The editor displayed Published afterward. The Home sections remain the four defined in the CMS, and body fields keep the existing editor format.
- [Desktop](admin-ui-polish/04-page-editor-desktop.png) · [Mobile](admin-ui-polish/04-page-editor-mobile.png) · [Publish confirmation](admin-ui-polish/16-publish-confirmation-desktop.png)

## 2026-11-30 · AUI-03.3 · Complete

- Built the localized service matrix and reused the editor for service overview, featured video, capability order, and search metadata. Added the correctly scoped Add capability route and the capability editor’s inquiry-selection summary. The list displays actual Wagtail order. The existing workflow supports changing capability order.
- Verified at desktop and 390 and 320 px. Followed an existing service, opened Add capability with the correct parent and service, selected its demo, changed and saved capability positions, and opened the SEO editor. [Services](admin-ui-polish/05-services-desktop.png) · [Service editor](admin-ui-polish/06-service-editor-desktop.png) · [Capability editor](admin-ui-polish/07-capability-editor-desktop.png)

## 2026-11-30 · AUI-04 · Complete

- Applied the shared list, field, status, toolbar, and pagination components to Work Demos, Media Library, and Case Studies. Work Demos renders authorized placements and publishing checks for the selected record. The Media Library uses authorized routes for actual previews and supports file categories. Case Studies shows actual related services and permission state, with a route to edit the Work page.
- Verified selection and preview of a synthetic image in the scoped picker, keyboard dismissal, filtering to video files, the Work page destination, and the Case Study Editor. The four routes fit at desktop, 390, and 320 px. Existing creation POSTs were verified in AUI-03.1a. [Work demos](admin-ui-polish/08-work-demos-desktop.png) · [Media Library](admin-ui-polish/09-media-library-desktop.png) · [Case Studies](admin-ui-polish/10-case-studies-desktop.png) · [Case study editor](admin-ui-polish/11-case-study-editor-desktop.png) · [Media picker](admin-ui-polish/15-media-and-demo-picker-desktop.png)

## 2026-11-30 · AUI-05 · Complete

- Applied the shared list and form components to [Inquiries](../../backend/templates/workspace/inbox.html), [Inquiry Details](../../backend/templates/workspace/inquiry_detail.html), [Settings](../../backend/templates/workspace/brand.html), [Users & access](../../backend/templates/workspace/staff_list.html), and the linked forms. The assignment dialog uses the same validated form as the inquiry detail page. Added status views, assignee and sort filters, and settings links scoped to the active brand and role. Consolidated the primary action style in the shared shell.
- Verified 1440, 390, and 320 px layouts with Chromium. Tested a Pashto inquiry’s right-to-left message, assignment and status update, filtering by the new assignee, adding a note, and dismissing the deletion confirmation. Saved a synthetic Settings draft, checked the read-only domain and language details, and exercised Navigation, SEO, notification recipients, Add user, and role filtering. A scoped Automex Editor received HTTP 403 for the Infinity inquiry, Infinity settings, and Owner-only staff list.
- The final backend suite passed all 39 tests on disposable PostgreSQL. Django reported no system check issues. Both admin JavaScript files passed `node --check`. Browser checks and screenshots used synthetic records and local routes.
- The mockup controls follow the existing CMS workflows. The service list reads Wagtail order and capability order is editable in the service editor. Content editors retain their existing field formats, preview opens the draft handoff, and publication continues through review and approval. No hosted admin was changed.

## Review captures

| Screen | Desktop | Mobile |
|---|---|---|
| Sign in | [Desktop](admin-ui-polish/01-sign-in-desktop.png) | [Mobile](admin-ui-polish/01-sign-in-mobile.png) |
| Dashboard | [Desktop](admin-ui-polish/02-dashboard-desktop.png) | [Mobile](admin-ui-polish/02-dashboard-mobile-full.png) |
| Website Pages | [Desktop](admin-ui-polish/03-website-pages-desktop.png) | [Mobile](admin-ui-polish/03-website-pages-mobile-full.png) |
| Add page | [Desktop](admin-ui-polish/03-add-page-desktop.png) | [Mobile](admin-ui-polish/03-add-page-mobile.png) |
| Page Editor | [Desktop](admin-ui-polish/04-page-editor-desktop.png) | [Mobile](admin-ui-polish/04-page-editor-mobile.png) |
| Services | [Desktop](admin-ui-polish/05-services-desktop.png) | [Mobile](admin-ui-polish/05-services-mobile.png) |
| Service Editor | [Desktop](admin-ui-polish/06-service-editor-desktop.png) | [Mobile](admin-ui-polish/06-service-editor-mobile.png) |
| Capability Editor | [Desktop](admin-ui-polish/07-capability-editor-desktop.png) | [Mobile](admin-ui-polish/07-capability-editor-mobile.png) |
| Work Demos | [Desktop](admin-ui-polish/08-work-demos-desktop.png) | [Mobile](admin-ui-polish/08-work-demos-mobile.png) |
| Media Library | [Desktop](admin-ui-polish/09-media-library-desktop.png) | [Mobile](admin-ui-polish/09-media-library-mobile.png) |
| Case Studies | [Desktop](admin-ui-polish/10-case-studies-desktop.png) | [Mobile](admin-ui-polish/10-case-studies-mobile.png) |
| Case Study Editor | [Desktop](admin-ui-polish/11-case-study-editor-desktop.png) | [Mobile](admin-ui-polish/11-case-study-editor-mobile.png) |
| Inquiries | [Desktop](admin-ui-polish/12-inquiries-inbox-desktop.png) | [Mobile](admin-ui-polish/12-inquiries-inbox-mobile.png) |
| Inquiry Details | [Desktop](admin-ui-polish/13-inquiry-details-desktop.png) | [Mobile](admin-ui-polish/13-inquiry-details-mobile.png) |
| Settings | [Desktop](admin-ui-polish/14-settings-desktop.png) | [Mobile](admin-ui-polish/14-settings-mobile.png) |
| Assign inquiry | [Desktop](admin-ui-polish/17-assign-inquiry-desktop.png) | [Mobile](admin-ui-polish/17-assign-inquiry-mobile.png) |
| Users & access | [Desktop](admin-ui-polish/19-users-and-access-desktop.png) | [Mobile](admin-ui-polish/19-users-and-access-mobile.png) |
| Add user | [Desktop](admin-ui-polish/20-add-user-desktop.png) | [Mobile](admin-ui-polish/20-add-user-mobile.png) |

## 2026-11-30 · Editorial and workspace follow-up

The [plan](../../plans/backend/admin-ui-polish.md#editorial-and-workspace-follow-up) records six fixes from the review. The starting checks reproduced stale draft content, silent brand changes, and a preview handoff to the public hostname. The existing 39 tests passed on disposable PostgreSQL. Implementation begins with AUI-06.

### 2026-11-30 · AUI-06 · Complete

- Website Pages, Services, Work Demos, and Case Studies share a [revision lookup and status calculation](../../backend/content/editorial_lists.py). Search and filters use editorial titles, slugs, related services, and media. The lists identify older live versions while staff work on new revisions.
- All six editorial integration tests passed on disposable PostgreSQL. The regression checked a submitted demo's caption, video filter and draft placement, a case study's revised title and permission, and a renamed service whose published API title remained unchanged. Browser captures follow under AUI-11.

### 2026-11-30 · AUI-07 · Complete

- [Workspace navigation](../../backend/brands/admin_views.py) uses roles for the selected brand. Links into an unavailable section guide staff to an authorized workspace with a POST switch. An expressly filtered cross-brand view labels the viewed brand independently of the workspace selector.
- Passed 15 dashboard, editorial, and access tests on disposable PostgreSQL, including both directions of the mixed-role switch, persistent session selection, and direct unauthorized access. Browser captures follow under AUI-11.

### 2026-11-30 · AUI-08 · Complete for local backend acceptance

- The [preview handoff](../../backend/content/admin_previews.py) uses per-brand environment settings. Local defaults point to separate loopback frontends. Staging and recovery require explicit origins, and production defaults to the brand domains. Without an origin, the handoff reports unavailability and retains no new grant.
- Seven media, preview, and operations tests passed on disposable PostgreSQL. Verified both brand origins, the exact issued revision, locale and media scoping, expiry, and the missing-origin response. Hosted Astro playback still requires configured staging frontends.

### 2026-11-30 · AUI-09 · Complete

- The Services list links to the appropriate language directory's [order editor](../../backend/templates/workspace/editor_order.html), shared with capability ordering. A new revision field stores service order while existing records fall back to tree order.
- All 15 editorial, public API, and publishing tests passed on disposable PostgreSQL. The regression checked invalid duplicate positions, draft preview, unchanged live Home and Services order before approval, and matching public order after approval. The migration was applied to the disposable test database.

### 2026-11-30 · AUI-10 · Complete

- The shared [creation form](../../backend/content/admin_forms.py) offers matching parent pages, available catalog services and compatible translation sources. A capability inherits its service from its parent. A linked translation keeps its source, type, and translated parent fixed.
- Eight editorial integration tests passed. Checked valid and invalid parent choices, inheritance despite an unrelated submitted service key, scoped linked translation creation, rejection of a changed translation type, and existing field-level errors. Admin JavaScript passed its syntax check. Browser captures follow under AUI-11.

### 2026-11-30 · AUI-11 · Complete

- Embedded Wagtail Draftail in the [custom editor](../../backend/templates/workspace/editor_form.html). The editor uses Wagtail's existing content features and a shared dialog for web and scoped page links. Content editing follows the selected language direction. Form submission flushes the current editor state, including changes made immediately before clicking Save draft.
- All 45 Django tests passed on disposable PostgreSQL. Django system and migration checks passed. Admin JavaScript syntax checks passed. The rich-text regression verified stored headings, emphasis, lists and links, invalid content, and rejection of another locale's page link.
- Chromium checked all six fixes at 1440, 390, and 320 px. Fixed mobile overflow in the order table and Draftail controls. Confirmed both Dari and Pashto editing direction, keyboard dismissal of the scoped link dialog, and the local Pashto preview exchange. Saved an external link and a scoped internal page link through the browser, reopened the draft to verify both, and created a capability that inherited its service. Captures use synthetic records.
- Migration `0006_contentpage_service_order` was applied to the disposable review databases. Existing environments need that migration when the code is released. Hosted preview still needs the two staging frontend origins and an end-to-end check on those sites.

## Follow-up desktop and mobile captures

| Screen | Desktop | Mobile |
|---|---|---|
| Work Demos | [Desktop](admin-ui-polish/follow-up/06-work-demos-desktop.png) | [Mobile](admin-ui-polish/follow-up/06-work-demos-mobile.png) |
| Case Studies | [Desktop](admin-ui-polish/follow-up/06-case-studies-desktop.png) | [Mobile](admin-ui-polish/follow-up/06-case-studies-mobile.png) |
| Switch workspace | [Desktop](admin-ui-polish/follow-up/07-workspace-switch-desktop.png) | [Mobile](admin-ui-polish/follow-up/07-workspace-switch-mobile.png) |
| Preview handoff | [Desktop](admin-ui-polish/follow-up/08-preview-desktop.png) | [Mobile](admin-ui-polish/follow-up/08-preview-mobile.png) |
| Services | [Desktop](admin-ui-polish/follow-up/09-services-list-desktop.png) | [Mobile](admin-ui-polish/follow-up/09-services-list-mobile.png) |
| Service order | [Desktop](admin-ui-polish/follow-up/09-service-order-desktop.png) | [Mobile](admin-ui-polish/follow-up/09-service-order-mobile.png) |
| Add capability | [Desktop](admin-ui-polish/follow-up/10-add-capability-desktop.png) | [Mobile](admin-ui-polish/follow-up/10-add-capability-mobile.png) |
| Create translation | [Desktop](admin-ui-polish/follow-up/10-create-translation-desktop.png) | [Mobile](admin-ui-polish/follow-up/10-create-translation-mobile.png) |
| Pashto rich-text editor | [Desktop](admin-ui-polish/follow-up/11-rich-text-desktop.png) | [Mobile](admin-ui-polish/follow-up/11-rich-text-mobile.png) |

### 2026-11-30 · AUI-12 · Complete

- Applied [migration 0006](../../backend/content/migrations/0006_contentpage_service_order.py) to the local `automex_infinity_db` used by the development admin on port 8000. Django's plan listed only the addition of the service order field. The migration completed successfully.
- Verified the new PostgreSQL `jsonb` column, passed `migrate --check` and `manage.py check`, and received HTTP 200 from the dashboard and Services routes through an authenticated Django client. The running server returned HTTP 200 from readiness and redirected a signed-out admin request to sign-in.

### 2026-11-30 · AUI-13 · Complete

- Made [Users & Access](../../backend/templates/workspace/staff_list.html) a standalone section with one Owner-only entry beneath Settings in the shared [sidebar](../../backend/templates/workspace/base.html). The link uses the existing people icon, and the list and staff forms share the same section name. The [Settings tabs](../../backend/brands/settings_ui.py) cover site and account settings.
- All 16 brand and editorial admin tests passed. Checked both brand Settings pages, active navigation on the staff list and Add user form, and denial of direct access for scoped staff. Chromium verified the sidebar and mobile menu at 1440, 390, and 320 px, including opening and dismissing Add user.

### 2026-11-30 · AUI-14 · Complete

- Added All users, Active, and Inactive tabs inside [Users & Access](../../backend/templates/workspace/staff_list.html), reusing the [shared list tabs](../../backend/templates/workspace/list_tabs.html) and existing account status filter. Tabs show the current view, keep search and role filters, and start on the first page.
- Eight brand and access tests passed on disposable PostgreSQL. Chromium verified keyboard and click navigation, combined filters, active states, Add user, and denial for scoped staff at 1440, 390, and 320 px.

### 2026-11-30 · AUI-15 · Complete

- Rebuilt [Account](../../backend/templates/workspace/account.html) in the shared admin shell on the existing URL. It reuses Wagtail account panels, form validation, preference storage, and password updates, with branded tabs and form controls. The [account view](../../backend/brands/account.py) serves uploaded photos under the signed-in user’s account and supports removal.
- Nine brand and access tests passed on disposable PostgreSQL, including profile and locale updates, notification preferences, invalid and successful password changes, session continuity, avatar upload and removal, and scoped staff access. Chromium passed 1440, 390, and 320 px checks for navigation, tab keyboard controls, and validation focus. [Desktop](admin-ui-polish/follow-up/15-account-desktop.png) · [Mobile](admin-ui-polish/follow-up/15-account-mobile.png)

### 2026-11-30 · AUI-16 · Complete

- Updated the [shared shell](../../backend/templates/workspace/base.html) to show the selected brand’s name and mark, with a globe for All brands. Moved Users & Access below Inquiries and placed the logout button alongside Settings in the sidebar footer.
- Made the brand selector borderless. The avatar opens Profile, Account, Settings, and Log out. Both logout controls share the Wagtail POST form. Profiles with an uploaded photo display it in the header.
- Thirteen brand and dashboard tests passed on disposable PostgreSQL. Chromium verified brand switching, keyboard use, profile photo and menu actions, navigation order, and logout at 1440, 390, and 320 px. Desktop and mobile review images are stored locally under [follow-up](admin-ui-polish/follow-up/) and excluded by `.gitignore`.

### 2026-11-30 · AUI-17 · Complete

- Refined the [profile dropdown and sidebar](../../backend/templates/workspace/base.html) with aligned menu rows, a clear account name, and a red logout action. Settings and Log out share one column in the footer. The brand mark renders directly on the sidebar and the header photo uses a plain circular frame.
- Thirteen brand and dashboard tests passed. Chromium verified both brands, the All brands globe, menu focus and dismissal, a real profile image, and stacked red logout at 1440, 390, and 320 px. Desktop and mobile captures remain local under `progress/backend/admin-ui-polish/follow-up/`.

### 2026-11-30 · AUI-18 · Complete

- Aligned Settings on the left and the icon-only red Log out button on the right within the same [sidebar footer row](../../backend/static/workspace/shell.css). The icon has an accessible Log out label and uses the existing Wagtail POST form.
- Thirteen brand and dashboard tests passed. Chromium checked All brands with Settings expanded, Automex, and Infinity at 1440, 390, and 320 px. Verified row alignment, responsive width, and keyboard logout. The two local footer captures are excluded by `.gitignore`.

### 2026-11-30 · AUI-19 · Complete

- The [workspace selector](../../backend/brands/admin_views.py) offers authorized companies. New and legacy All brands sessions default to Automex when accessible and to Infinity for Infinity-only staff. Explicit company choices stay selected through reloads.
- The dashboard and its drilldowns use the selected company and its role permissions. Authorized cross-company list filters remain separate from the header.
- All 49 Django tests passed on disposable PostgreSQL. Chromium verified the default, the two choices for an Owner, switching, and reload persistence at 1440, 390, and 320 px.

### 2026-11-30 · AUI-20 · Complete

- Redesigned the [shared sign-in template](../../backend/templates/wagtailadmin/login.html) and [responsive stylesheet](../../backend/static/workspace/auth.css). Removed both logos and the English badge. The Website Admin panel and form sit side by side on wider screens and stack on phones. The form uses Wagtail’s username label and groups Remember me and Forgot password above the full-width submit button.
- All 49 Django tests passed on disposable PostgreSQL. Chromium verified the layout at 1440, 768, 390, and 320 px, with no horizontal overflow. Checked keyboard order and visible focus, required fields, invalid credentials, password-reset navigation, and successful sign-in to the requested page. Django coverage also verified the Remember me session. The local development sign-in route returned HTTP 200.
- The [desktop preview](admin-ui-polish/follow-up/20-sign-in-desktop.png) and [mobile preview](admin-ui-polish/follow-up/20-sign-in-mobile.png) are stored locally under the existing Git ignore rules.

### 2026-11-30 · AUI-21 · Complete

- Extended the [shared authentication shell](../../backend/templates/workspace/auth_base.html) to the [reset request](../../backend/templates/wagtailadmin/account/password_reset/form.html), email confirmation, [new password form](../../backend/templates/wagtailadmin/account/password_reset/confirm.html), invalid or used link, and success states. Sign-in and recovery share the CSS artwork, typography, form fields, and validation styling. Wagtail handles the routes, email, tokens, validation, and password update.
- All 50 Django tests passed on disposable PostgreSQL. The regression test checked CSRF-enabled submissions, identical responses for known and unknown email addresses, email delivery to the local test outbox, linked field errors, token reuse, and sign-in with the updated password. Chromium completed the flow at 1440, 768, 390, and 320 px, including keyboard focus, invalid email, weak and mismatched passwords, and recovery from a used link. The local development server rendered the custom Forgot password page.
- Replaced the local [sign-in desktop](admin-ui-polish/follow-up/20-sign-in-desktop.png) and [sign-in mobile](admin-ui-polish/follow-up/20-sign-in-mobile.png) previews. Added [Forgot password desktop](admin-ui-polish/follow-up/21-forgot-password-desktop.png) and [mobile](admin-ui-polish/follow-up/21-forgot-password-mobile.png), plus [new password desktop](admin-ui-polish/follow-up/21-reset-password-desktop.png) and [mobile](admin-ui-polish/follow-up/21-reset-password-mobile.png). The remaining recovery state previews are in the same local folder. All review captures follow the existing Git ignore rules.

### 2026-11-30 · AUI-22 · Complete

- A fresh request to port 8000 returned the current CSS under the original URL. Supplying the original `login.css` to the current template in Chromium reproduced the reported unstyled identity panel and narrow form.
- Moved the shared sign-in and recovery stylesheet to [auth.css](../../backend/static/workspace/auth.css) and updated the [authentication shell](../../backend/templates/workspace/auth_base.html) to load the new URL. A normal reload in the same Chromium session fetched the new URL and displayed the desktop split layout. Sign-in and Forgot password also stacked correctly on mobile without horizontal overflow.
- Django found the stylesheet through staticfiles, the served file matched the source, and all 11 brand and account tests passed. Refreshed the local [desktop](admin-ui-polish/follow-up/20-sign-in-desktop.png) and [mobile](admin-ui-polish/follow-up/20-sign-in-mobile.png) sign-in captures and the corresponding Forgot password captures from port 8000.

### 2026-11-30 · AUI-23 · Complete

- Added one [favicon partial](../../backend/templates/workspace/favicon.html) to the dashboard and authentication layouts. The admin tab uses the existing brand-kit favicon for the selected company, with a globe drawn from the shared admin icon for sign-in and recovery.
- All 14 Django brand and dashboard tests passed on disposable PostgreSQL. Chromium at 1440 and 390 px verified the globe on sign-in and Forgot password, the default Automex icon, and the Infinity icon after switching and reloading. Each icon served successfully and decoded in Chromium, and all three ICO files contain valid 16, 32, and 48 px sizes.

### 2026-11-30 · AUI-24 · Complete

- Recorded the owner's removal of the original sign-in mockup and updated the [design index](../../designs/admin-dashboard/README.md) and backend plans to point to the current implementation and review record.
- Git showed one tracked image deletion. Verified the replacement template and review heading and confirmed no Markdown links reference the retired image.

### 2026-11-30 · AUI-25 · Complete

- Made the three shared admin favicons circular with transparent corners. Added a small inset to the Automex mark to keep it inside the circle. The [favicon partial](../../backend/templates/workspace/favicon.html) uses new URLs so browsers fetch the updated assets.
- Verified the alpha channel at 16, 32, and 48 px and reviewed the rendered sizes. Chromium at 1440 and 390 px confirmed delivery and decoding on sign-in and Forgot password, the default Automex dashboard, and Infinity after workspace switching and reload.

### 2026-12-02 · AUI-26 · Complete

- Added direct publishing to the shared editor for pages, work demos, and public settings. Removed the submission and approval actions. Save draft keeps the current live revision in place, and the dashboard and list filters show Draft and Published. Preserved preview, revision history, and restore-to-draft.
- Ran 29 focused Django tests on disposable PostgreSQL covering scoped publication, draft preservation, stale revisions, service order, media validation, and both brands' end-to-end API flow. Chromium clicked Save draft, Publish, and Unpublish through the shared editor for Automex English at 1440 px and Infinity Pashto at 390 px and checked each resulting public API state.

### 2026-12-02 · AUI-27 · Complete

- Added an Owner-only [delete confirmation](../../backend/templates/workspace/editor_delete.html) for all managed page types, work demos, Media Library files, and public settings. It identifies the brand and language and lists the child pages affected by a subtree deletion. The [deletion service](../../backend/content/deletion.py) clears aliases, references, and affected revision data while preserving translations, the other brand, and reusable files.
- Media deletion protects files still referenced by a draft or live record. The new migration records pending cleanup so the original and rendition can be removed after commit and retried after storage failures or a paired backup. Documented `manage.py purge_deleted_media` in the [runbook](../../operations/RUNBOOK.md#retry-media-file-cleanup).
- All 56 Django tests passed on disposable PostgreSQL 14. The deletion tests covered Owner and Publisher access, CSRF, a changed confirmation scope, separate translations and brands, routes and previews, demo placement cleanup, image/video/caption removal, protected logos, and a retried storage failure. Applied the migration to a separate temporary database and confirmed `makemigrations --check --dry-run` found no changes.
- Chromium completed confirmed deletion on the Automex desktop and Infinity mobile editors and checked that reopening the editor returned 404. Hosted deployment and migration remain pending.

### 2026-12-02 · AUI-28 · Complete

- Media Library deletion now automatically unlinks the file from live, draft, and historical demo and logo records in the same brand. It keeps remaining media, clears unusable placements, and unpublishes demos that become empty. Spoken clips that lose their final caption leave the affected demo and remain in the library.
- Added a red trash control on media cards and editor actions, a clearer confirmation panel, and initial focus on Cancel. The dialog explains automatic unlinking before confirmation.
- All 21 focused Django tests passed on disposable PostgreSQL, including linked heroes, posters, captions, logos, mixed demos, history and file cleanup. Chromium verified the 44 px control, confirmation focus, public hero unlinking, and asset revocation at 1440 px for Automex English and 390 px for Infinity Pashto. The migration check reported no changes.

### 2026-12-02 · AUI-29 · Complete

- Added a pencil on Media Library cards and a shared-UI [title dialog](../../backend/templates/workspace/media_edit.html). Editors and Publishers can rename files in their assigned brands, and Owners can rename files for either brand. Renaming preserves source files, renditions, and published placements.
- All 13 focused Django tests passed on disposable PostgreSQL. Checked title validation, CSRF, cross-brand restrictions, and unchanged public photo delivery. Chromium verified keyboard access, focus, Cancel and Save title for Automex at 1440 px and Infinity at 390 px. The migration check reported no changes.
