# v1 frontend development progress

[Frontend v1 plan](../../plans/frontend/v1-development.md)

## 2026-11-30 · FE-02.1 · Complete

- Prepared the English Automex and Dari Infinity [Home Services mockups](../../designs/public-website/README.md#services-section). Each shows six service cards and a link to the full directory. Automex uses mist, navy, and red accents. Infinity uses ice blue, deep blue, and cyan accents with right-to-left reading order.
- Opened all four PNGs and compared the desktop exports with the existing heroes. Checked wrapping, layout, and localized route targets in Chromium at 1440, 768, 390, and 320 px. Verified keyboard focus order at the export widths, a minimum 44 px link height, and left-pointing navigation arrows on the Dari layout. The lowest tested text and action contrast was 6.86:1 for Automex and 6.45:1 for Infinity.
- The PNGs are ready for design review. Live service links, CMS publishing behavior, and Infinity’s Pashto and English layouts remain part of broader frontend development and acceptance.

## 2026-11-30 · FE-01.1 · Complete

- Created the Automex and Infinity app trees and the shared UI tree from the [project structure guide](../../tech-stack/PROJECT-STRUCTURE.md). Empty `.gitkeep` files make the directories available in a fresh checkout.
- A local `python3` filesystem check confirmed 16 leaf directories per app and four for shared UI, with empty markers as the only files in the new trees. The FE-01.1 plan links resolved, and `git diff --cached --check` passed.
- The parent FE-01 step still needs workspace manifests, dependency and runtime setup, and independent build checks.

## 2026-12-01 · FE-01.2 · Complete and ready for review

- Initialized both Astro apps and the shared npm workspace. Added separate site origins and development ports, standalone server builds, and server-only API settings for Django over local HTTP or the existing private HTTPS socket. The [frontend setup guide](../../apps/README.md) documents both modes.
- On local Node 24.23, `npm ci` from the lockfile passed. `npm run check` reported zero errors and warnings. Separate `npm run build -w` commands produced each server build without API credentials. A strict `tsc --noEmit` check matched 11 Home, site, inquiry, and error fixtures against the shared TypeScript types.
- Started the built servers locally with separate fixture credentials. Both roots returned 200 with their default language and direction. Checked the HTML and client output for the test credentials and upstream origin. The SSR pages emitted no browser script or direct API request.
- The public API path on `api.automex.tech` returned 404. From the authorized VPS account, the shared frontend client used the certificate-verified private listener and the matching server credentials. Site settings and Home both returned 200 for Automex English and Infinity Dari, Pashto, and English. Verified live API reads on the VPS and browser-facing output with local fixtures. Frontend deployment and public staging acceptance remain pending review.

## 2026-12-01 · FE-01.3 · Local frontends verified with the private staging API

- Direct SSH socket forwarding could not open the VPS socket. A local Git-ignored helper relayed connections through the existing Automex SSH login and verified the private HTTPS certificate. The two Astro processes received separate brand credentials at runtime. The existing development servers on 4321 and 4322 were preserved.
- Added the optional [server-side request timeout](../../apps/README.md#public-frontend-setup). A disposable loopback server confirmed that the 5-second default still rejects a slower response while the explicit override allows it. Both workspace checks and builds passed on Node 24.
- With a 25-second test timeout, local Automex returned HTTP 200 in English on port 4341. Local Infinity returned HTTP 200 with the expected language and direction for Dari, Pashto and English on port 4342. These requests used the published staging Home content. No frontend was deployed to the VPS.

## 2026-12-01 · FE-01.4 · Frontend developer and agent guide verified

- Expanded the [frontend README](../../apps/README.md) with the implemented features, app and shared package entry points, local Django setup, environment settings, standalone build commands, and verification workflow. The private staging instructions include an SSH relay that can be started from a fresh checkout without the existing machine-local helper.
- Checked all 13 repository links and syntax-checked six shell examples. Ran the documented relay with verified private TLS and both Astro startup examples on separate loopback ports. The published Automex English Home and Infinity Dari, Pashto and English Homes each returned HTTP 200 with the expected language and direction. Test processes and the relay directory were removed after verification.

## 2026-12-01 · FE-02.2 · Complete and ready for design review

- Added 16 [Home quote and footer mockups](../../designs/public-website/README.md#quote-section-and-footer). They use the supplied logos and fonts, and each quote button points to the localized Contact page. The footer shows proposed navigation for layout review.
- Rendered the 1440 px and 390 px PNGs with a local Node and Chromium review script and opened all exports for visual review. Checked the prototypes at 1440, 768, 390, and 320 px for overflow, font loading, link destinations, arrow and reading direction, and the original logo orientation. Verified visible keyboard focus and tab order at the export widths. Link targets are at least 44 px high. The lowest checked text contrast was 5.26:1 for Automex and 6.00:1 for Infinity.
- Reviewed Dari and Pashto RTL and both English LTR layouts, including the Latin copyright line in RTL. The mockup copy awaits editorial review. Live CMS navigation and the Contact form remain implementation checks. Mobile navigation states and the other public references remain open under FE-02.

## 2026-12-01 · FE-02.3 · Complete and ready for design review

- Added and visually inspected 10 [navigation mockups](../../designs/public-website/README.md#mobile-menu-and-infinity-language-switcher). They cover the Automex English mobile menu and the Infinity mobile menu and desktop and mobile language switcher in Dari, Pashto, and English. The exports reuse the supplied hero artwork, logos, colors, and fonts.
- Rendered the PNGs with a local Node, Playwright, and Chromium prototype. Checked mobile menus at 320, 390, and 768 px and Infinity's switcher from 320 to 1440 px. Verified reading direction, logo orientation, unclipped controls, targets at least 44 px high, visible keyboard focus, Escape and focus return, outside dismissal, and switching between disclosures. The lowest checked text contrast was 5.26:1 for Automex and 5.96:1 for Infinity.
- Used API fixtures to verify exact Home and nested capability alternate URLs, omitted the missing alternate, and hid the switcher for an empty alternate list. Live CMS navigation and the Astro interactions remain FE-03 implementation and verification work. Pause for review at this checkpoint.

## 2026-12-01 · FE-03 · Complete and ready for review

- Implemented the approved navigation and footer for both Astro apps. Automex defaults to `/en/`, and Infinity defaults to `/prs/` with Pashto and English alternatives. The shared layout uses published links and site settings, localized controls, an authorized logo route, and the brand-kit logo fallback. Published CMS headings and introductory content are available inside the shell.
- `npm run check` and `npm run build` passed in both workspaces on Node 24. Playwright checked the built apps with sample CMS data at 320, 390, 768, 1024, and 1440 px. Verified all four brand and locale combinations, fonts, current-page markers, skip navigation, keyboard focus and dismissal, 44 px menu targets, exact nested alternate paths, empty alternate lists, isolated contact text, and same-origin browser requests and images. HTTP checks passed for root redirects, aliases, 404 and 503, both branded icons, and authorized logo `GET` and `HEAD`.
- Ran the same route resolver over the certificate-verified private hosted API from the authorized VPS account. Home and Site returned 200 for Automex English and all three Infinity locales. Checked the two published alternatives per Infinity locale and the published logo for all four combinations. Hosted frontend deployment and browser verification remain pending.
- Local review builds use sample CMS data at [Automex](http://127.0.0.1:4331/en/) and [Infinity](http://127.0.0.1:4332/prs/). FE-04 covers the designed Home sections.

## 2026-12-01 · FE-04 · Complete and ready for review

- Built Hero, Services, Featured Work, and the Contact call to action using the [Home design references](../../designs/public-website/README.md#current-home-assets) and the existing layout. Wagtail supplies the copy, actions, editorial ordering, and approved media. The hero uses brand artwork when there is no published hero media. Featured Work requires a published case study in the active locale.
- Read the published Home, site settings, linked pages, and Home media through the certificate-verified private hosted API. Each of the four brand and locale combinations returned six services, two case studies, a hero image, and 13 linked destination pages. The local review builds use those captured public responses. Published host content and configuration were left in place.
- `npm run check` and `npm run build` passed for both workspaces on Node 24. Compared the browser output against the captured Wagtail responses in Chromium at 320, 390, 768, 1024, and 1440 px. Opened desktop and mobile captures and checked the four language layouts, keyboard focus, link destinations, Infinity language switching, and same-origin media. Verified image `HEAD`, byte ranges and `416`, and exercised captioned video, missing hero media, and an empty Featured Work response with local test data.
- The Django tests `test_work_visibility_and_reviewed_home_and_navigation` and `test_rendition_range_and_independent_placement_revocation` passed on disposable PostgreSQL. A local response change also appeared on the next page load without rebuilding Astro. Joint hosted publication and deployment verification remain in FE-11.
- Review the local builds at [Automex English](http://127.0.0.1:4341/en/), [Infinity Dari](http://127.0.0.1:4342/prs/), [Infinity Pashto](http://127.0.0.1:4342/ps/), and [Infinity English](http://127.0.0.1:4342/en/).

## 2026-12-01 · FE-04 · Home image caption review change

- Applied the [ADM-04 Home display rule](../../requirements/WEBSITE-REQUIREMENTS.md#4-shared-admin-and-inquiry-requirements) to both brands. The Home template omits image captions and uses the published image alternatives and demo case study titles. The shared media component still supports video captions and caption tracks.
- `npm run check` and `npm run build` passed on Node 24. Restarted the local previews and checked all four locales in Chromium from 320 to 1440 px using the captured published Wagtail responses. Verified that images loaded with their original alt values and without visible captions, that case study titles matched Wagtail, and that the test video still rendered its caption and track.

## 2026-12-01 · FE-04.1 · Complete and ready for review

- Reduced the visual scale of Home and the shared published-page layout using fluid gutters, a 76 rem content cap, smaller hero and section headings, and tighter cards and spacing. The service grid uses one column below 600 px, two below 1024 px, and three from 1024 px. The Home hero stacks below 768 px and the mobile navigation is available below 1024 px.
- `npm run build` and `npm run check` passed on Node 24. Local Chromium previews using the published Wagtail snapshot passed Home checks at 14 widths from 320 to 2560 px in all four brand and language combinations. At five representative widths, Services, Contact, Work, About, and Privacy returned 200 and fit without horizontal overflow. Verified keyboard focus, the mobile menu, and Infinity's language picker. Compared 390, 1440, and 2560 px measurements against the previous build and visually reviewed desktop and mobile captures. At 1440 px, the Automex hero shortened from 760 to 565 px and the Infinity Dari hero from 728 to 638 px.
- The refreshed local builds are available at the FE-04 review URLs above.

## 2026-12-01 · FE-04.2 · Complete and ready for review

- Applied the [Automex Home hero refinement](../../plans/frontend/v1-development.md#fe-042--refine-the-automex-home-hero-and-header). The full-width hero starts behind a dark translucent header with a white treatment of the bundled Automex logo. The hero fills at least the initial viewport and expands for small or short screens. The artwork blends into the background, and the new “Web, software & automation” line introduces the published Wagtail heading, summary, and actions.
- `npm run build` and `npm run check` passed on Node 24 for both apps. Verified the final build in Chromium using the published Wagtail snapshot at 15 Automex viewport sizes from 320 px to 2560 px, including landscape. Reviewed mobile and desktop captures and verified copy, media, hero and header dimensions, quote and services destinations, visible keyboard focus, and mobile menu dismissal. The standard header passed checks on Automex Contact and Services and all three Infinity Home locales at desktop and mobile sizes.
- Review [Automex Home](http://127.0.0.1:4341/en/) locally. Hosted frontend verification remains in FE-11.

## 2026-12-01 · FE-04.2 · Mobile hero review refinement

- Centered the Automex Home headline, summary, and stacked actions below 768 px. Added side padding for the copy and capped mobile action widths so longer labels wrap within the available space. Removed the Automex eyebrow at every width. See the [FE-04.2 plan](../../plans/frontend/v1-development.md#fe-042--refine-the-automex-home-hero-and-header).
- `npm run build` and `npm run check` passed for both Astro apps on Node 24. Chromium verified [Automex Home](http://127.0.0.1:4341/en/) at 15 viewport sizes from 320 px to 2560 px using the published Wagtail snapshot. Verified the full headline is white, checked the 767–768 px layout transition, and tested a longer action label at 320 px. Reviewed the 390 px capture and checked mobile keyboard navigation and all three Infinity Home locales.

## 2026-12-01 · FE-04.2 · Single-row mobile hero actions

- Updated the [FE-04.2 mobile review layout](../../plans/frontend/v1-development.md#fe-042--refine-the-automex-home-hero-and-header) to keep both Automex hero actions in one centered row below 768 px. Buttons size to their labels and share the available width when longer copy wraps. Adjusted mobile headline width, line spacing, and summary wrapping using the published Wagtail text.
- `npm run build` and `npm run check` passed for both apps on Node 24. Reviewed the 390 px [Automex Home](http://127.0.0.1:4341/en/) capture and verified 15 viewport sizes in Chromium from 320 px to 2560 px using the published Wagtail snapshot. At 320 px, two long test labels wrapped inside the same row without horizontal overflow. Checked keyboard navigation and the three Infinity Home locales.

## 2026-12-01 · FE-04.2 · Automex header and mobile dropdown

- Updated the [FE-04.2 header](../../plans/frontend/v1-development.md#fe-042--refine-the-automex-home-hero-and-header) with a translucent blur over the Automex hero. The mobile dropdown aligns to the hamburger, highlights the current CMS link, and separates the quote action with a divider. The panel scrolls independently when its contents exceed the available height.
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium verified [Automex Home](http://127.0.0.1:4341/en/) using the published Wagtail snapshot at 15 sizes from 320 px to 2560 px. Reviewed the 390 px dropdown capture, verified scrolling at 667 × 375 px, and checked opening, dismissal, focus return, and the quote destination. Also checked the standard headers on Automex Contact and Services and the Infinity language switcher in all three locales.

## 2026-12-01 · FE-04.2 · Desktop header quote link

- The [Automex Home desktop header](../../plans/frontend/v1-development.md#fe-042--refine-the-automex-home-hero-and-header) displays the quote link as white text and an arrow. The link has no background or border at rest or on hover.
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium verified the link appearance, 44 px target, and keyboard focus at 1024 and 1440 px. Also checked the filled mobile dropdown action at 390 and 1023 px, the standard Automex headers, and the three Infinity Home locales. [Local preview](http://127.0.0.1:4341/en/).

## 2026-12-01 · FE-04.3 · Infinity Home hero and header

- Adapted the shared Home layout for Infinity with an ice-blue hero, a light blurred header, a compact headline and artwork, and centered mobile copy and actions. The desktop quote link uses text and an arrow. The mobile dropdown groups navigation links above the quote action. Wagtail continues to supply the Home copy, links, logo, and artwork. See the [FE-04.3 plan](../../plans/frontend/v1-development.md#fe-043--adapt-the-home-hero-and-header-for-infinity).
- Infinity English uses Space Grotesk and Inter from the Automex font definitions. Dari and Pashto use Noto Naskh Arabic. Removed the shared eyebrow markup and added the no-eyebrow rule to the public requirements, brand guidelines, and design guide.
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium passed 15 viewport sizes from 320 px to 2560 px for each Infinity locale and Automex English using the published Wagtail snapshot. Reviewed desktop and mobile captures and verified text direction, loaded fonts, CTA destinations, the dropdown divider, keyboard navigation, and language switching. Checked that the standard header remained on the Contact routes.
- Local previews [Dari](http://127.0.0.1:4342/prs/), [Pashto](http://127.0.0.1:4342/ps/), and [English](http://127.0.0.1:4342/en/).

## 2026-12-01 · FE-04.3 · Infinity hero scale review

- Increased Infinity Home's headline and artwork sizing as recorded in the [FE-04.3 plan](../../plans/frontend/v1-development.md#fe-043--adapt-the-home-hero-and-header-for-infinity). Compared with the previous build at 390 and 1440 px, the headline increased by about 4–7% and the artwork by about 5–6%.
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium compared eight viewport sizes from 320 px to 2560 px across all three Infinity locales and Automex, using the published Wagtail snapshot. Confirmed loaded artwork, no horizontal overflow, the mobile action row, and matching Automex layout measurements. Reviewed mobile and desktop captures.

## 2026-12-01 · FE-04.3 · Infinity header cleanup

- Removed the lower rule on Infinity Home and blended the existing logo image's light backing into the blurred header. The language switcher trigger uses text and icons with a transparent surface while retaining its focus outline and language options. See the [FE-04.3 plan](../../plans/frontend/v1-development.md#fe-043--adapt-the-home-hero-and-header-for-infinity).
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium verified five viewport sizes from 320 to 1440 px across all three Infinity locales and Automex using the published Wagtail snapshot. Checked the logo blending in captures at 390 and 1440 px, the trigger at rest, on hover, and while expanded, and keyboard focus and dismissal. Checked the standard Contact headers.

## 2026-12-01 · FE-04.2 · Borderless Automex Home header

- Removed the Home header's outer border and tapered the Automex backdrop into the hero. See the [FE-04.2 plan](../../plans/frontend/v1-development.md#fe-042--refine-the-automex-home-hero-and-header).
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium confirmed zero border widths on all four edges of the [Automex Home](http://127.0.0.1:4341/en/) header and hero at five sizes from 320 to 1440 px. Reviewed the transition at 390 and 1440 px and verified both mobile menus and all three Infinity locales.

## 2026-12-01 · FE-04.4 · Automex Home services design

- Refined the [Automex Home services section](../../plans/frontend/v1-development.md#fe-044--refine-the-automex-home-services-section) with borderless white cards, soft navy shadows, mist icon tiles, and red action arrows. The service directory action is a text-and-arrow link. The CMS still supplies the six service cards and their destinations.
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium verified nine Automex viewport widths from 320 to 2560 px and checked the three Infinity locales at 390 and 1440 px using the published Wagtail snapshot. Reviewed Automex mobile and desktop captures, verified hover and keyboard focus, and opened all six service pages and the directory link by keyboard at mobile and desktop widths.
- [Local Automex services preview](http://127.0.0.1:4341/en/#home-services).

## 2026-12-01 · FE-04.4 · Infinity Home services design

- Shared the [Home services styling](../../plans/frontend/v1-development.md#fe-044--refine-the-automex-home-services-section) with Infinity. The cards, icon tiles, and arrows are borderless, the directory action is a text link, and a cyan dash replaces the dot on the Infinity Services title.
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium verified nine widths from 320 to 2560 px for each Infinity locale and Automex with the published Wagtail snapshot. Confirmed RTL card and arrow order, keyboard focus, and all seven service destinations per locale at mobile and desktop widths. Reviewed Dari captures at 390 and 1440 px.

## 2026-12-01 · FE-04.4 · Service card color and hover review

- Restored the original ice-blue-to-white gradient on Infinity's Home service cards. Removed the service-title underline on hover and keyboard focus for both brands. See the [FE-04.4 plan](../../plans/frontend/v1-development.md#fe-044--refine-the-automex-home-services-section).
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium verified the Infinity gradient, both brands' title and arrow styles, and visible keyboard focus at 390, 768, and 1440 px across all four brand and locale combinations. Opened all seven published destinations per locale by keyboard at mobile and desktop widths.

## 2026-12-01 · FE-04.5 · Automex Featured Work cards

- Matched the [Automex Featured Work cards](../../plans/frontend/v1-development.md#fe-045--refine-the-automex-home-featured-work-cards) to Services with borderless surfaces, soft navy shadows, and red arrow feedback. The section action is a text-and-arrow link. Published covers, demo titles, summaries, and destinations persist.
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium verified eight Automex widths from 320 to 2560 px and all three Infinity locales at mobile and desktop widths using the published Wagtail snapshot. Verified image loading, card layout and hover, visible keyboard focus, and the two case studies and directory destinations at 390 and 1440 px. Reviewed mobile and desktop captures.
- [Local Automex Featured Work preview](http://127.0.0.1:4341/en/#home-work).

## 2026-12-01 · FE-04.5 · Infinity Featured Work cards

- Shared the [Featured Work card and link styling](../../plans/frontend/v1-development.md#fe-045--refine-the-automex-home-featured-work-cards) with Infinity. Preserved its original ice-blue gradient, removed card and arrow borders, and replaced the title dot with a cyan dash.
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium verified eight viewport widths from 320 to 2560 px for all four brand and locale combinations using the published Wagtail snapshot. Reviewed Dari captures at 390 and 1440 px and checked the gradient, dash, cover loading, RTL card and arrow order, keyboard focus, and the three work destinations per locale on mobile and desktop.

## 2026-12-01 · FE-04.6 · Infinity Home quote section

- Replaced the dot above the [Infinity quote heading](../../plans/frontend/v1-development.md#fe-046--refine-the-infinity-home-quote-section) with a cyan dash, fit the published heading on one line, and removed the decorative background motif on narrow screens. Longer headings can wrap.
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium confirmed the single-line quote heading at ten widths from 320 to 2560 px in all three Infinity locales using the published Wagtail snapshot. Verified longer-label wrapping at 320 px, visible focus and the localized Contact links at mobile and desktop widths, and the existing Automex quote section.

## 2026-12-01 · FE-03.1 · Public link and current-route styling

- Applied the [FE-03.1 link styling](../../plans/frontend/v1-development.md#3-fe-03--build-the-shared-layout-and-locale-routing) to both sites. Replaced hover underlines on standalone links with brand text colors. The desktop and mobile header mark the current route through text color and `aria-current`, using a lighter red on Automex's dark Home header. Updated the CSS Modules guide.
- Both apps passed `npm run build` and `npm run check` on Node 24. Chromium verified Home, Services, and Contact at 320, 390, 1023, 1024, and 1440 px in all four brand and locale combinations using the published Wagtail snapshot. Verified the current route, hover-only color changes, absence of navigation dots, Home and footer link states, language picker, and keyboard focus.

## 2026-12-01 · FE-03.2 · Responsive footer review

- Refined the [shared footer](../../plans/frontend/v1-development.md#fe-032--refine-the-shared-public-footer) into brand, navigation, and contact groups, with a separate copyright and Privacy row. Navigation and contact headings are localized. The displayed links and contact details use the published settings.
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium verified eight widths from 320 to 2560 px for Automex and all three Infinity locales. Checked published links, Privacy on the interior route, contact URLs, keyboard order, loaded logos, and RTL alignment. Disposable local fixtures passed with empty optional groups and long email and navigation labels. Reviewed Automex and Dari mobile and desktop captures.
- Local previews [Automex](http://127.0.0.1:4341/en/#site-footer), [Infinity Dari](http://127.0.0.1:4342/prs/#site-footer), [Infinity Pashto](http://127.0.0.1:4342/ps/#site-footer), and [Infinity English](http://127.0.0.1:4342/en/#site-footer).

## 2026-12-01 · FE-03.2 · Previous footer restored

- Restored the footer markup, styles, and localized labels from before `e01a4c7` in response to Owner review. The [footer plan](../../plans/frontend/v1-development.md#fe-032--refine-the-shared-public-footer) records the reversal.
- Verified the implementation files match the prior revision. Both Astro apps passed `npm run build` and `npm run check` on Node 24. Chromium confirmed the original footer structure on Automex English and all three Infinity locales at 390 and 1440 px using the published Wagtail snapshot.

## 2026-12-01 · FE-04.7 · Home patterns and frontend handoff

- Documented the [Home design patterns](../../designs/public-website/README.md#reuse-the-home-design-patterns) and [shared component conventions](../../brand-kit/CSS-MODULES.md#reuse-shared-components) for both brands. The current page design uses the restored footer structure. Updated the project map to show existing Astro entry points and shared components and linked the active plan and progress logs from their indexes.
- Checked the changed Markdown links and headings and ran `git diff --check`. Against the user's running previews, HTTP checks verified Home, Services, expected LTR or RTL direction, and four same-origin published images per locale. The [FE-04.7 plan](../../plans/frontend/v1-development.md#fe-047--document-the-home-design-patterns-and-frontend-handoff) records the handoff. No frontend processes or local environment files were changed.
- Review [Automex](http://127.0.0.1:4341/en/) and Infinity [Dari](http://127.0.0.1:4342/prs/), [Pashto](http://127.0.0.1:4342/ps/), and [English](http://127.0.0.1:4342/en/). FE-02 still tracks the missing design references. FE-05 is the next implementation step and covers the Services directory, service pages, and capability media.

## 2026-12-01 · FE-02.4 · Services directory ready for design review

- Created eight [Services directory mockups](../../designs/public-website/README.md#services-directory-mockups) for Automex English and Infinity Dari, Pashto, and English. The design uses the existing header and footer, the published Services introduction and Home service cards, and the localized Home quote panel. See the [FE-02.4 plan](../../plans/frontend/v1-development.md#fe-024--design-the-services-directory).
- Built a browser-only design prototype from the user's running loopback previews. Chromium checked 320, 390, 599, 600, 768, 1023, 1024, and 1440 px in all four brand and locale combinations. Verified the published copy, six cards and their order, linked service and Contact destinations, visible keyboard focus, and RTL order and arrows. Opened all eight PNGs and verified their dimensions.
- The Services directory is ready for review before FE-05 implementation. Main service and capability references remain under FE-02.

## 2026-12-01 · FE-05.1 · Implemented the Services directory

- The Owner approved FE-02.4. Implemented its design for Automex English and Infinity Dari, Pashto, and English. Both directories render their published Wagtail title, introduction, and ordered services. They use the Home cards and the current locale's published Home Contact panel. See the [implementation plan](../../plans/frontend/v1-development.md#fe-051--implement-the-services-directory).
- Node 24 passed `npm run build` and `npm run check` for both apps. A separate route check exercised missing and unavailable Home responses, wrong-locale responses, aliases, and the Contact route. The directory still returned HTTP 200 when the optional quote content was unavailable.
- Chromium checked the four running previews at nine widths from 320 to 1920 px. Verified one, two, and three columns, visible keyboard focus, RTL card order and arrows, mobile navigation, and Infinity's directory translations. Compared desktop and mobile captures against all eight approved mockups. Matched all six cards and the quote copy against Home in each locale. All 24 service links and four Contact destinations returned HTTP 200.
- Review [Automex English](http://127.0.0.1:4341/en/services/) and Infinity [Dari](http://127.0.0.1:4342/prs/services/), [Pashto](http://127.0.0.1:4342/ps/services/), and [English](http://127.0.0.1:4342/en/services/). Service detail and capability templates and their media acceptance checks remain under FE-05.

## 2026-12-01 · FE-05.2 · Implemented service and capability pages

- The Owner approved both directories and authorized the detail templates. Built the [shared layouts](../../designs/public-website/README.md#service-and-capability-layouts) for published service goals, ordered capabilities, rich text, approved featured videos, and capability demos. Parent links follow canonical paths. The quote panel and header quote links carry the source, service, and capability to Contact for FE-07. See the [FE-05.2 plan](../../plans/frontend/v1-development.md#fe-052--implement-service-and-capability-pages).
- Node 24 passed `npm run build` and `npm run check` for both apps. Loopback integration verified all 24 service routes and 156 capability routes with published Wagtail data. Chromium checked representative pages in all four brand and locale combinations at nine widths from 320 to 1920 px, including keyboard focus, language links, and RTL. The four SEO galleries served one same-origin image each. Cybersecurity and capability pages without media omitted their empty media sections. Contact links with the selection query returned HTTP 200.
- The running Wagtail previews supplied neither a Digital Marketing featured video nor a Video Marketing demo. Isolated builds with synthetic media verified play and seek in Chromium, same-origin images and posters, WebVTT, byte ranges (`206` and `416`), and removal of a capability and media reference when the fixture API withdrew them. Actual Wagtail video publication and unpublication checks remain pending.
- Review Digital Marketing and SEO on [Automex English](http://127.0.0.1:4341/en/services/digital-marketing/) ([SEO demo](http://127.0.0.1:4341/en/services/digital-marketing/seo/#work-examples)) and Infinity [Dari](http://127.0.0.1:4342/prs/services/digital-marketing/), [Pashto](http://127.0.0.1:4342/ps/services/digital-marketing/), and [English](http://127.0.0.1:4342/en/services/digital-marketing/).

## 2026-12-02 · FE-05.3 · Redesigned service and capability pages

- Built full-width image, video, and branded Home-artwork heroes. Separated the published overview from the full capability sections, which render in Wagtail order with the published description, optional media, and detail and work links. Capability detail pages group the approved gallery by example. See the [FE-05.3 plan](../../plans/frontend/v1-development.md#fe-053--redesign-service-and-capability-pages).
- Both Astro apps passed `npm run build` and `npm run check` on Node 24. Verified all 24 service routes and representative detail pages with live Wagtail content through the running loopback previews. Chromium checked eight widths from 320 to 1920 px, full-width hero layout, keyboard focus, directional arrows, locale links, quote selections, published inline copy, and SEO galleries in all four brand and locale combinations. The Home and Services directory entry points also passed smoke checks.
- No live service tested had a published video hero. Isolated built apps verified the video hero, inline and gallery media, native playback and seeking, captions, posters and HTTP byte ranges. Live Wagtail video review remains open when media is published.
- Review the published image hero on [Automex Web Services](http://127.0.0.1:4341/en/services/web-services/) and the fallback hero and capability sections on [Automex Digital Marketing](http://127.0.0.1:4341/en/services/digital-marketing/), [Infinity Dari](http://127.0.0.1:4342/prs/services/digital-marketing/), [Pashto](http://127.0.0.1:4342/ps/services/digital-marketing/), and [English](http://127.0.0.1:4342/en/services/digital-marketing/).

## 2026-12-02 · FE-10.1 · Both public frontends deployed

- Released both Astro apps from `54d52ad68125e4cd866a02b0cdf3041345b9989d` as separate enabled systemd user services on `automex`. Both apps passed `npm run check` and `npm run build` on Node 24. Added the two tracked hero artwork files to the release archive after the first build identified them as required inputs. Verified both loopback listeners and the owner-only runtime settings.
- Preserved the existing public TLS certificates and routed both domain pairs through Automex Nginx. A first readiness check reached an old Nginx worker, then passed on retry after waiting for the new workers. Verified HTTPS on the apex and `www` hosts, root redirects, twenty rendered routes, locale direction, stylesheets, image ranges, cross-brand media rejection, and backend admin access. The Contact pages were checked by GET. Published video playback and inquiry end-to-end acceptance remain open.
- Found a second Infinity apex address, `162.255.119.108`, on both authoritative Namecheap nameservers alongside the VPS address, `178.16.140.16`. The secondary address returned a legacy redirect to HTTP `www` and timed out on 443. The VPS address served the new app with a valid certificate. Held legacy deletion pending DNS correction. Archived the old landing page and its private Nginx config on the VPS and verified the archive checksum.

## 2026-12-02 · FE-10.1 · Infinity DNS corrected and legacy site retired

- Removed the Namecheap `@` URL Redirect Record forwarding to `http://www.infinity-solutions.pro/`. Verified that both authoritative nameservers, Cloudflare, and Google returned only `178.16.140.16` for the Infinity apex and `www` records.
- Verified the deployed sites from the workstation before legacy removal. Both apex and `www` addresses passed TLS checks and returned the expected root redirects. Both brands served twenty representative Home, Services, service detail, and Contact pages across the four locales. Verified LTR and RTL direction, static CSS, published image ranges, and brand-scoped media access.
- Verified the root-only rollback archive checksum and the active Infinity public upstream. Removed `/home/infinity/apps/Infinity-landing-page` and its old private Nginx vhost using `vps-infinity`, then verified that port `12080` was no longer listening. The archive remains in `/root/backups/automation-excellence-frontend-before-54d52ad/`. Repeated the public HTTPS checks after removal.

## 2026-12-02 · FE-10.2 · Restored local staging previews

- Reproduced HTTP 503 on both running Astro previews. Their process environment pointed to the literal `/tmp/ae-vps-api.REPLACE_ME` directory, which lacked the socket and certificate. Confirmed that the VPS private listener was ready and authenticated the existing local app credentials for all four configured locales.
- Started the private SSH relay and both Astro dev processes in one local terminal session. Verified Home and Services returned HTTP 200 on port 4341 for Automex English and on port 4342 for all three Infinity locales. Checked locale direction and HTTP 206 from the published image route in each locale.
- Updated the [local staging setup](../../apps/README.md#test-with-the-private-staging-api) to request the current relay directory and verify readiness using the relay certificate before Astro starts. Checked the shell snippet syntax and confirmed it stops when given the placeholder path.

## 2026-12-02 · FE-10.3 · Marketing and capability layouts deployed

- Both apps passed `npm run check` and `npm run build` on Node 24.20.0 using the local brand kit. Transferred the compiled output and tracked runtime inputs, installed the locked runtime dependencies on the VPS, and verified both candidates on private loopback ports. The raw brand kit stayed in the workspace.
- Released both frontend services at `e4a2fed415f37b09256a69a1e45ceb16cb492c01`, switching them one at a time and checking the other site during each cutover. Both previous pointers retain `d1eb5ada1681b929f24dbd788f6c829609b002ce`. After both switches, public HTTPS passed on the apex and `www` hosts. Verified Home, Services, two service details and Contact in all four locales, with the expected document direction and published CSS, image and MP4 responses.
- Confirmed the new [Automex Digital Marketing service](https://automex.tech/en/services/digital-marketing/) and [SEO capability](https://automex.tech/en/services/digital-marketing/seo/) layouts. Case study MP4 byte ranges returned 206 across all four locales. Each site rejected the other brand’s media URL. Browser playback and inquiry submission were outside this HTTP release check.

## 2026-12-02 · FE-06.1 · Case study gallery local verification

- Reproduced the omitted gallery on the live Automex English and Infinity Dari IntelliCart pages. Added the localized Work Examples section to the [shared case study layout](../../packages/ui/src/site/SiteLayout.astro). Existing media figures render the images, video controls, captions and scoped supporting media. Empty galleries omit the section.
- `npm run check` and `npm run build` passed for both apps on local Node 22.16. The [plan](../../plans/frontend/v1-development.md#fe-061--show-published-case-study-galleries) covers Automex English and Infinity Dari, Pashto, and English. Hosted Node 24 builds and media checks are pending.

## 2026-12-02 · FE-06.1 · Case study galleries live on both sites

- Built `d1eb5ada1681b929f24dbd788f6c829609b002ce` on the VPS with Node 24.20.0. `npm ci`, `npm run check`, and `npm run build` passed. Checked both builds on private listeners, then switched each public frontend separately. Preserved `54d52ad68125e4cd866a02b0cdf3041345b9989d` as the previous frontend release.
- Verified both public IntelliCart and Job Prep pages for Automex English and Infinity Dari, Pashto, and English. All eight pages served one cover image and two playable videos. All 24 scoped media requests returned HTTP 206 with the expected image or MP4 content type. Both brands rejected the other brand’s cover reference. The Services directory and the Web Services detail returned HTTP 200 in each locale.
- Chrome at 1280px and 390px loaded the covers and played both the 1920 × 1080 and 720 × 1280 clips on all eight pages. Checked localized gallery headings, focusable video controls, one-column mobile and three-column desktop layouts, and right-to-left order for Dari and Pashto. Reviewed Automex English and Infinity Dari gallery screenshots at both widths. The [shared backend release](../backend/v1-development.md#2026-12-02--be-054--case-study-gallery-api-deployed) supplies the published cover as the first gallery image.

## 2026-12-02 · FE-05.4 · Automex service detail prototype ready for review

- Created a [single HTML prototype](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html) with inline CSS and JavaScript. It uses Automex Digital Marketing & SEO to explore a poster-led hero, a player that opens on demand, a full service overview, all eight capability sections, work examples, process, FAQ, and a local quote interaction with sample copy.
- Opened the file directly in Chromium and checked eight widths from 320 to 1920 px. Inspected desktop and mobile captures and verified the existing local showreel, seeking, gallery, mobile menu, FAQ, capability preselection, quote preview, and keyboard focus return.
- Review the [FE-05.4 plan](../../plans/frontend/v1-development.md#fe-054--prototype-the-service-detail-redesign) before adapting the prototype to Astro or adding editorial fields.

## 2026-12-02 · FE-05.4 · Capability layout revised after review

- Updated the [Automex HTML prototype](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html) after Owner feedback on the one-sided capability layout. Grouped all eight capabilities by topic, using an image-left SEO feature, a two-column social and email section, and a dark video-right feature. Related text-only sections pair the full description with example deliverables.
- Reviewed desktop, tablet, and mobile captures. The direct-file Chromium check verified topic anchors, capability order, mirrored desktop images, mobile stacking, gallery and showreel playback, focus return, FAQ, and the local quote preview across the eight test widths. See the [FE-05.4 plan](../../plans/frontend/v1-development.md#fe-054--prototype-the-service-detail-redesign).

## 2026-12-02 · FE-05.4 · Reference-led Automex service design

- Compared the Automex service served at port 4341 with the service API contract and the three supplied visual references. The review file now carries the published goal, both overview paragraphs and all eight capability titles, summaries and descriptions in Wagtail order. The SEO placement is an image. The seven capability video placements and the hero matched the first 32 KiB of the existing automotive sample.
- Replaced invented deliverable lists, FAQ and process copy with the published scope and gallery actions. Added a centered three-frame hero, a responsive capability grid and topic filters. The illustrations, grouping and local brief are prototype elements. The preview links open the running Automex app.
- Direct-file Chromium checks passed at 320, 390, 510, 650, 720, 768, 1024, 1440 and 1920 px. Compared the page text and destinations programmatically with the rendered service, inspected desktop and mobile captures, and tested keyboard navigation, filters, scopes, gallery image, film playback and seeking, dialog focus return, and the preselected project brief. HTTP checks found the work-examples anchor on all eight capability pages. Owner design review is pending. [FE-05.4 plan](../../plans/frontend/v1-development.md#fe-054--prototype-the-service-detail-redesign)

## 2026-12-02 · FE-05.5 · Implemented the Automex Digital Marketing design

- Adapted the [HTML design](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html) to the Automex service renderer. The centered filmstrip, overview, topic filters, expandable capability scopes and work examples use published Wagtail data in editorial order. Approved media opens in a keyboard-accessible preview, with a same-origin link as the browser fallback. The compact header uses the shared site navigation. Quote actions carry the service and canonical source path to Contact. [Implementation plan](../../plans/frontend/v1-development.md#fe-055--implement-the-automex-digital-marketing--seo-design)
- Both apps passed `npm run check` and `npm run build` on local Node 22.16. Chrome checked the [staging-backed Automex preview](http://127.0.0.1:4344/en/services/digital-marketing/) at nine widths from 320 to 1920 px. Compared its goal, overview, eight capabilities and gallery links with the published content used in the design. Verified topic filters, keyboard disclosures, mobile menu, media dialog focus, quote destinations, related routes and Infinity locale direction. Reviewed desktop and mobile captures.
- The published film displayed a still and played in the local staging preview. The media route returned HTTP 206 for sampled byte ranges. A native seek on the published clip timed out over the relay. Isolated builds verified completed seeking with a browser-compatible copy of the sample, and covered posters, caption tracks, changed ordering, added capabilities, missing media and browsing with JavaScript disabled. The broader FE-05 publication checks remain open.

## 2026-12-02 · FE-05.6 · Automex video posters and Home quote section

- Replaced browser-generated stills with Wagtail posters or two new ImageGen fallbacks. Encoded the landscape (1280 × 720, 44,068 bytes) and portrait (720 × 1280, 33,644 bytes) assets with `cwebp`. The media dialog starts only the selected video. The page uses the published Home quote content through the shared component and keeps the shared footer and compact header. Contact links retain the service and source. [Implementation plan](../../plans/frontend/v1-development.md#fe-056--improve-automex-marketing-video-loading-and-reuse-the-home-quote-section)
- `npm run check`, `npm run build`, and `git diff --check` passed locally on Node 22.16. Chrome checked the [Automex staging-backed preview](http://127.0.0.1:4341/en/services/digital-marketing/) at six widths from 320 to 1920 px. Desktop and mobile used the new poster, and the browser made zero video requests before opening playback, including after scrolling. The published film began in 3.1 seconds in the observed relay run. The player requested only that film, returned HTTP 206 for a sampled range, and restored keyboard focus on close. The quote content and footer matched Home.
- The isolated Automex build verified landscape playback in 0.8 seconds in the observed local run, portrait playback and sizing, Wagtail poster precedence, caption forwarding, and the shared quote fallback when the Home lookup returns 503. Production playback remains unverified for this change.

## 2026-12-02 · FE-05.7 · Automex SEO capability mockup

- Created the [single HTML review file](../../designs/public-website/automex/services/digital-marketing/seo/capability-detail-concept.html) using the SEO page under Digital Marketing as the representative Automex English capability. The introduction, scope and two demo groups use content from the local staging-backed preview. The prototype uses the Home quote and footer snapshot and the published SEO quote selection. The [design plan](../../plans/frontend/v1-development.md#fe-057--prototype-an-automex-capability-detail-page) awaits Owner review before implementation.
- Ran a local Chromium/Playwright direct-file check at 320, 390, 768, 820, 1024, 1440 and 1920 px. Reviewed desktop and phone captures. Confirmed local fonts and images loaded, the layout fit each width, the parent link and gallery anchor worked, and the mobile menu and three media dialogs supported keyboard access and Escape. Closing a dialog returned focus to its trigger.
- Both video orientations played from the existing local originals. Chromium requested no video before interaction. Verified the service, capability and source parameters on each quote action. The site navigation and Contact destinations use the local Automex preview on port 4341.

## 2026-12-02 · FE-05.7 · Service-led capability design revision

- Revised the [same SEO review file](../../designs/public-website/automex/services/digital-marketing/seo/capability-detail-concept.html) after Owner feedback. Matched the [service reference](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html) with inset navigation, a centered two-color headline, pill action and three overlapping panels. The scope leads into alternating illustrated and video features above the Home quote and footer.
- Opened both HTML files directly in Chromium and visually compared their desktop openings. Inspected the mobile opening and full desktop page. A local Playwright run checked seven widths from 320 to 1920 px, image and font loading, mobile menu and section navigation, both illustration triggers, both video orientations, Escape, focus return and the contextual quote URLs. No video requests occurred before interaction. The [revised design](../../plans/frontend/v1-development.md#fe-057--prototype-an-automex-capability-detail-page) is ready for Owner review.

## 2026-12-02 · FE-05.8 · Implemented the Automex capability layout

- Applied the approved design through the Automex capability route for every service family. The centered hero uses published media or Home artwork. The inset header points back to the parent service and available sections. The gallery keeps published examples, media order and captions. The closing section uses the Home quote component and the shared site footer. The quote links include the stable service key, capability reference and canonical source path. [Implementation plan](../../plans/frontend/v1-development.md#fe-058--implement-the-approved-automex-capability-layout)
- Ran `npm run check`, `npm run build` and `git diff --check` on local Node 22.16. Chromium checked the [staging-backed SEO preview](http://127.0.0.1:4341/en/services/digital-marketing/seo/) at six widths from 320 to 1920 px. Reviewed desktop and mobile captures and checked the Home closing content and footer, keyboard navigation and focus return, SEO, Video Marketing, Business Websites and CRM Automation, the Marketing service dialog and the three Infinity Home locales.
- Chromium requested zero videos while loading and scrolling the SEO page. The selected media returned HTTP 206. In the observed staging-backed run the landscape clip started in 2.8 seconds and the portrait clip in 1.6 seconds. The published portrait clip has no CMS poster or dimensions and starts with the landscape fallback. The player adapts to its intrinsic orientation after obtaining metadata from the selected stream.
- The compiled app against a disposable fixture API verified mixed media, a published poster and caption track, portrait and landscape playback, invalid media omission, branded artwork when usable media is absent, the Home lookup fallback, and direct media links with JavaScript disabled. Contact form preselection belongs to FE-07. Production deployment and playback verification remain pending.

## 2026-12-02 · FE-05.9 · Automex service fallback heroes

- Added one fallback image for each Automex service key, shared by its service and capability detail pages. Reused existing Web Services and Digital Marketing artwork and generated illustrative scenes for Software Development, Mobile App Development, AI & Automation and Cybersecurity. The final images ship with the Automex app as 1280-pixel WebPs of approximately 29–79 KiB each. [Implementation plan](../../plans/frontend/v1-development.md#fe-059--use-service-artwork-for-automex-fallback-heroes)
- Published capability hero images and videos still take priority. Published featured videos remain eligible on main service pages. A capability without hero media shows the service image and keeps its approved demos in the gallery.
- Both workspaces passed `npm run check` and `npm run build`. Chromium against the compiled app and a disposable API fixture verified all six service and capability artwork choices at 390 and 1440 px, a single artwork request across the three frames, published image and video priority, missing and invalid hero media, and no video requests before playback. Keyboard playback and focus return passed. The staging-backed [CRM Automation preview](http://127.0.0.1:4341/en/services/ai-automation/crm-automation/) rendered the AI & Automation fallback. Production deployment remains pending.

## 2026-12-02 · FE-05.10 · Marketing capability rows

- Restructured the Automex English Digital Marketing catalog into five desktop rows, preserving CMS order. Compact stacked cards use a title and actions. Other cards include the published summary. Each offers Read more and, when available, Play video in the existing accessible dialog. A scoped child-page lookup supplies the image or video when the parent placement alone cannot supply both. [Plan](../../plans/frontend/v1-development.md#fe-0510--restructure-automex-marketing-capability-cards)
- Both workspace checks and builds passed. Chromium checked the [local marketing page](http://127.0.0.1:4341/en/services/digital-marketing/#capabilities) at 320, 390, 720, 860, 1024 and 1440 px, measured the desktop rows and phone reading order, exercised topic filters, and played the SEO video with the keyboard. Closing the dialog restored focus. No video was requested before playback. The existing work examples and closing quote content, images and destinations matched the pre-change snapshot.
- All eight current capabilities had a published video. An isolated compiled build with fixture content verified that an image-only capability offered Read more alone, cards without images used illustrations, and the remaining video actions opened playable media. Production deployment remains pending.

## 2026-12-02 · FE-05.11 · Automex marketing catalog spacing

- Removed the topic filters from the English Digital Marketing page. The heading now leads straight into the eight published capabilities. Increased row gaps and card padding, and placed the two compact cards side by side at tablet widths. [Plan](../../plans/frontend/v1-development.md#fe-0511--refine-the-automex-marketing-catalog-spacing)
- The Automex workspace passed `npm run check` and `npm run build`. Chromium checked ten widths from 320 to 1920 px on the [local staging-backed preview](http://127.0.0.1:4341/en/services/digital-marketing/#capabilities). Verified card order, actions, responsive placement and horizontal fit, and visually reviewed desktop and phone captures.
- Scrolling requested no videos. Playing the SEO video and closing it with Escape returned focus to its trigger. Work examples and the closing quote matched their pre-change content, images and links. Verification was local.

## 2026-12-02 · FE-05.12 · SEO image gallery and videos

- Split approved demos on the [Automex English SEO page](http://127.0.0.1:4341/en/services/digital-marketing/seo/#work-examples) into a light image gallery and navy video section. Each retains its published captions and descriptions and opens the existing media viewer. [Plan](../../plans/frontend/v1-development.md#fe-0512--separate-seo-images-and-videos)
- Ran the Automex workspace’s `npm run check` and `npm run build`. Chromium checked six widths between 320 and 1440 px on the local staging-backed route. Reviewed phone and desktop captures, opened the published audit image and played its walkthrough by keyboard. Escape restored focus to each trigger. No video request preceded activation.
- Exercised the compiled route with mixed, image-only, video-only and empty fixture galleries. Each item appeared once, and empty sections and work links were omitted as applicable.

## 2026-12-02 · FE-05.13 · Shared Automex capability gallery

- All Automex English capability routes now render the same Image gallery and Videos sections as SEO. The common renderer uses each capability’s published media and accessible labels. [Plan](../../plans/frontend/v1-development.md#fe-0513--use-the-seo-gallery-on-all-automex-capabilities)
- The Automex workspace passed `npm run check` and `npm run build`. Followed the six service directory links on the staging-backed local preview and checked every one of the 39 linked capability pages. Fourteen showed both sections, and 25 had no demo media. Each eligible item appeared once, in order within its section. Empty galleries had no work link.
- On [Business Websites](http://127.0.0.1:4341/en/services/web-services/business-websites/#work-examples), Chromium verified placement at 320, 390, 800 and 1440 pixels, keyboard previews, video playback and focus return. Scrolling downloaded no video. A disposable fixture on a non-SEO route in the compiled app verified image-only, video-only, mixed and empty galleries.

## 2026-12-02 · FE-05.14 · Shared Automex service detail layout

- Reused the Digital Marketing layout across all six Automex English service pages. The three-panel hero uses published media or artwork for the current service. On the five added routes, a featured video can appear under Work examples while the hero uses the service image. Capability cards follow Wagtail order, with Read more and available Play video actions. The pages use the Home quote panel and shared footer. [Plan](../../plans/frontend/v1-development.md#fe-0514--apply-the-digital-marketing-design-to-all-automex-services)
- The Automex workspace passed `npm run check` and `npm run build`. Chromium checked all six routes at 320, 390, 768, 900 and 1440 px on the local staging-backed preview. Verified the matching hero, 39 capability links, contextual quote URLs, responsive card rows and absence of video requests before playback. On Web Services and Digital Marketing, keyboard playback and focus return passed and the first Read more action opened its capability. Digital Marketing’s catalog, work and quote copy, links and images matched the earlier preview.
- The compiled app against a disposable fixture verified the service artwork fallback, published hero, standalone featured video, child media from the current service, rejection of child media from a different service, and a page without capabilities. [Web Services preview](http://127.0.0.1:4341/en/services/web-services/)

## 2026-12-02 · FE-05.15 · Infinity service and capability detail pages

- Shared the service and capability templates between Automex and Infinity. Infinity uses its scoped Wagtail media and capabilities, its own Home quote section, and locale-specific routes and labels. Dari and Pashto use Noto Naskh Arabic with mirrored columns, directional arrows and the shared language switcher. [Implementation plan](../../plans/frontend/v1-development.md#fe-0515--apply-the-detail-page-designs-to-infinity)
- Saved six landscape WebPs and one portrait WebP in the [Infinity fallback artwork folder](../../apps/infinity/src/assets/service-heroes/). The built-in image generator used wide editorial studio scenes with frosted ice blue, indigo and cyan, no text or logos, and a subject centered for a wide crop. Subjects cover an e-commerce storefront, operations dashboard, mobile apps, workflow board, marketing performance and server access controls. The portrait prompt used frosted blue glass panels and cyan light on indigo. Published hero media and posters take priority.
- Both frontend workspace checks and builds passed. The local staging-backed preview uses published hero media for Web Services and Digital Marketing and service artwork for the other four families in each Infinity locale. [Dari](http://127.0.0.1:4342/prs/services/) · [Pashto](http://127.0.0.1:4342/ps/services/) · [English](http://127.0.0.1:4342/en/services/)
- Chromium checked all 18 Infinity service routes and representative capability galleries in each locale from 320 to 1440 px. Reviewed mobile and desktop layouts, checked locale alternatives and quote context, used the keyboard on the mobile menu and media dialogs, and verified on-demand playback and focus return in all three locales. Automex regression checks covered its six service routes, the Digital Marketing content snapshot and the SEO gallery.
- Followed all 117 published Infinity capability routes, 39 per locale. Each rendered the shared detail template with the correct document direction, contextual quote link, and gallery sections for the media available. Verification was local against staging content.

## 2026-12-02 · FE-10.4 · Shared service and capability layouts deployed

- Both Astro apps passed `npm run check` and `npm run build` on Node 24.20.0. Built with the local brand kit and transferred the compiled artifacts and tracked runtime inputs. Installed pinned Linux runtime dependencies and verified the candidates on private loopback ports.
- Deployed both frontends at `0b7a96037a18ed858e2f3701a175e6683e79128b` under `automex`, checking the other site during each restart. Retained `e4a2fed415f37b09256a69a1e45ceb16cb492c01` in both previous-release pointers. Verified the apex and `www` HTTPS routes, 24 service pages and 24 linked capability pages in Automex English and Infinity Dari, Pashto, and English.
- Confirmed the shared layout, locale direction, CSS, published image and MP4 byte ranges, and cross-brand media rejection. The [matching backend release](../backend/v1-development.md#2026-12-02--be-1112--backend-aligned-with-the-shared-layout-release) passed API readiness and Wagtail checks.

## 2026-12-02 · FE-04.8 · Shared Home header, hero and service catalog

- Applied the detail-page compact header, centered three-panel hero and card components to Automex and Infinity Home. The hero opens the local Services section, and the published directory link sits below the cards. The six categories use four desktop rows and preserve editorial order on phones. The cards use scoped service media or artwork for the current brand. [Plan](../../plans/frontend/v1-development.md#fe-048--apply-the-service-showcase-design-to-both-home-pages)
- Chromium checked all four Home previews at 320, 390, 600, 768, 860, 1024, 1440 and 1920 px. Reviewed desktop and phone captures, Dari and Pashto mirroring, phone menu and language controls, in-page focus, and two available videos per Home page. Video requests began on activation, and Escape returned focus. Compared published service links, Featured Work, quote content and footer with the original local pages.
- A disposable fixture verified fallback hero artwork, one and zero services, valid service video, and missing or mismatched service media. [Automex](http://127.0.0.1:4341/en/) · [Infinity Dari](http://127.0.0.1:4342/prs/) · [Infinity Pashto](http://127.0.0.1:4342/ps/) · [Infinity English](http://127.0.0.1:4342/en/)
- Both frontend checks and builds passed. Regression checks covered all six Automex service pages and confirmed that Digital Marketing’s catalog, work examples and quote content matched its earlier snapshot.

## 2026-12-02 · FE-04.8 · Shared Home layout deployed

- Verified the Home implementation was already on GitHub `main` at `41f6d4738260e08f49a6508e641b66ccb53d5118`. Built both pinned apps with the local brand kit on Node 24.20.0. Both workspace checks and builds passed. Staged the compiled artifacts and installed locked Linux runtime dependencies on the VPS.
- The private candidate and public HTTPS checks passed for both brands. Verified the Home hero, in-page Services link, six cards in the expected layout, two preview videos with preloading disabled, and CSS, image and video responses in all four locales. Checked a linked capability for each of the 24 service routes and verified brand-scoped media delivery.
- Switched the two frontend services independently under `automex`. Both prior artifacts at `0b7a96037a18ed858e2f3701a175e6683e79128b` remain available for rollback. The release used the existing backend at `0b7a96037a18ed858e2f3701a175e6683e79128b`.

## 2026-12-03 · FE-02.5 · Services directory mockup ready for review

- Prepared a single responsive [HTML mockup](../../designs/public-website/automex/services/services-directory-concept.html) for Automex English and Infinity Dari, Pashto and English. Used the published directory introductions, service order and descriptions, Home quote copy and footer links. Each brand uses its own artwork. The three hero panels link to the pictured services. [Design plan](../../plans/frontend/v1-development.md#fe-025--refresh-the-services-directory-concept)
- Served the prototype on loopback and ran Chromium with Playwright at 320, 390, 768, 1024 and 1440 px. All four views rendered six cards and loaded their artwork without horizontal overflow. Checked phone navigation, keyboard focus on the catalog, Escape and focus return from the video dialog, the Infinity language selector, RTL reading order and desktop and mobile captures.
- The browser issued no video request while scrolling the cards. Both published service videos played after activation in each locale. Verified the design prototype only. Owner approval is pending before changing the Astro directory.

## 2026-12-03 · FE-05.16 · Shared Services directory

- Implemented the [approved mockup](../../designs/public-website/automex/services/services-directory-concept.html) in both Astro routes. The three hero panels link to published services. The catalog uses each brand’s artwork, the directory’s descriptions and order, and the shared card and on-demand video components. It reuses the localized Home quote section and site footer. The mobile header uses the published Home quote label inside its menu. [Plan](../../plans/frontend/v1-development.md#fe-0516--implement-the-approved-services-directory)
- Both workspace checks and production builds passed with Node 24.20.0 using `npm run check` and `npm run build`. Chromium checked the staging-backed local previews at 320, 390, 650, 768, 920, 1024 and 1440 px. All four directories showed six correctly linked cards, the published descriptions, three hero destinations and matching brand images. Checked Dari and Pashto RTL placement, the language switch, keyboard navigation, and service detail navigation.
- Both videos in each locale played on activation. Scrolling through the cards made no video requests. Escape closed the player and restored focus. All four Home routes retained six cards, two video actions and matching quote headings and footer content. A disposable fixture on the compiled Automex route covered zero, one and two published services, custom headings, formatted introductions, a missing Home quote and unavailable or mismatched service media.
- Local previews with published CMS content: [Automex English](http://127.0.0.1:4341/en/services/), [Infinity Dari](http://127.0.0.1:4342/prs/services/), [Pashto](http://127.0.0.1:4342/ps/services/) and [English](http://127.0.0.1:4342/en/services/).

## 2026-12-03 · FE-02.6 · Work directory mockup ready for review

- Prepared one [Work directory HTML concept](../../designs/public-website/automex/work/work-directory-concept.html) for both brands. The two cards follow Home Featured Work and retain the published order, title, demo label, localized summary, cover, alternative text and case study URL for IntelliCart and Job Prep. The mockup pairs a short introduction with the compact header and each site’s Home quote and footer. [Design plan](../../plans/frontend/v1-development.md#fe-026--design-the-work-directory)
- Served the HTML alongside the Services concept on port 4343. Checked all four views in Chromium with Playwright at 320, 390, 600, 768, 1024 and 1440 px. Each cover decoded and all eight case study links returned HTTP 200. Verified mobile stacking, RTL desktop card order and arrows, Arabic-script font loading, active Work navigation, keyboard focus, Escape and the Dari-to-Pashto language switch. Reviewed desktop and phone captures and adjusted the RTL heading scale. The mockup awaits Owner review before frontend implementation.

## 2026-12-03 · FE-02.6 · Layered Work card previews

- Revised the approved structure’s two cards in the [HTML concept](../../designs/public-website/automex/work/work-directory-concept.html). Each card places the localized public cover in front of two angled project illustrations. The supporting [WebPs](../../designs/public-website/automex/work/card-images/) are decorative review assets. Each card keeps one keyboard destination and the published image alternative. [Plan](../../plans/frontend/v1-development.md#fe-026--design-the-work-directory)
- The public case study markup supplied one gallery image per project and locale. The built-in ImageGen tool supplied four new illustrative stills for the concept. The prompt set called for a navy and ivory shopper display, a seller packing station with parcels and an inventory board, an interview microphone and camera, and two feedback cards with a waveform and checkmark. Each used a tight studio composition with soft shadows and no text or logos.
- Chromium checked image decoding, both project links, keyboard navigation, language switching, RTL card and panel order, and overflow at 320, 390, 600, 768, 1024 and 1440 px across all four views. Reviewed desktop and phone captures. The design revision awaits Owner review.

## 2026-12-03 · FE-06.2 · Shared layered Work cards

- Applied the approved Work layout on both brands using the shared compact header, Home quote panel and site footer. The introduction comes from the published Work page. The approved headings are used when Wagtail supplies the default Work title. Custom CMS headings and rich text are preserved. [Plan](../../plans/frontend/v1-development.md#fe-062--implement-the-work-directory-and-layered-home-cards)
- Work and Home Featured Work share one card renderer. IntelliCart and Job Prep use their scoped published covers, descriptions and case study links, with the two approved supporting illustrations for each. Other case studies use their published cover when available. Home loads the layered images lazily. The brand and locale retain their published order, headings and demo labels.
- On Node 24.20.0, `npm run check` and `npm run build` passed for both apps. Chromium checked Work and Home with published CMS content in all four views at 320, 390, 600, 768, 1024 and 1440 px. Verified image decoding, mirrored cards, panels and arrows, the Dari-to-Pashto switch, keyboard focus, mobile menus, matching Home quote and footer, and HTTP 200 for both case study links in every locale. Reviewed desktop and phone captures.
- A disposable fixture checked the compiled Work route with a custom heading, an ordinary cover, a missing cover, an out-of-locale link and a 404 for unpublished Work. The first-case and last-case publication workflow remains open under FE-06 acceptance.

## 2026-12-03 · FE-06.3 · Published Work images and illustration fallback

- Home Featured Work and the Work directory render the published gallery pair behind the cover when the API supplies two eligible images. IntelliCart and Job Prep use the approved illustrations when the pair is absent or incomplete. [Frontend plan](../../plans/frontend/v1-development.md#fe-063--use-published-work-card-images-with-illustration-fallback) · [Backend verification](../backend/v1-development.md#2026-12-03--be-055--published-supporting-images-for-work-cards)
- Both workspace checks and production builds passed. A local fixture against the compiled apps verified complete, incomplete, empty and older responses in all four views. Chromium verified image decoding, no horizontal overflow and mirrored panel order at 320, 390, 768 and 1440 px. The attempt against the staging-backed preview stalled on media delivery and did not complete.

## 2026-12-03 · FE-06.4 · Automex IntelliCart case study mockup

- Prepared one [English HTML concept](../../designs/public-website/automex/work/intellicart/case-study-concept.html) for the [case study design step](../../plans/frontend/v1-development.md#fe-064--design-the-automex-intellicart-case-study). The marketplace demo uses Automex’s published overview and cover, the approved storefront and seller illustrations, and the Home quote and footer design. The published page had one image in its gallery at review time.
- Checked the local HTML preview with Playwright and Chromium at 320, 390, 600, 768, 1024 and 1440 px. Verified image decoding, page width, Work and section navigation, keyboard access to the mobile menu and gallery dialog, Escape dismissal and focus return. Reviewed full-page desktop and phone captures.
- Awaiting Owner design review before implementing the public page.

- Added a six-image review state under FE-06.4 with the cover, the storefront and seller illustrations, and three Automex sample workflow illustrations. The default preview still shows the cover alone. Playwright checked all six selections, image decoding, previous/next wraparound, keyboard lightbox controls, focus return and page width at 320, 390, 768 and 1440 px.

## 2026-12-03 · FE-06.5 · Shared case study detail pages

- Applied the approved Work detail layout to both brands. The shared page renders the scoped title, cover, rich text, related services, Home quote section and site footer. IntelliCart and Job Prep use their existing workflow illustrations. The gallery uses published images, shows thumbnails and full-size navigation with multiple images, and hides empty media sections. [Plan](../../plans/frontend/v1-development.md#fe-065--implement-the-approved-case-study-design)
- `npm run check` and `npm run build` passed on Node 24 for Automex and Infinity. The local Astro previews returned 200 for both projects in all four brand and locale combinations and rendered the current published cover and Home quote.
- Chromium verified the eight compiled routes with captured public project copy and controlled media at 320, 390, 768 and 1440 px. Checked single-image and six-image galleries, empty and video-only states, published order, scoped links, RTL arrows, keyboard navigation, Escape dismissal and focus return. A local MP4 and WebVTT fixture confirmed video loading on playback and caption loading in all four views. Production deployment remains pending.
- Follow-up styling removed underlines from case study links and the gallery’s Enlarge control. Inline links use weight and a tint, related services use outlined links, and gallery controls use the brand action color on hover. Both Astro checks and builds passed. Chromium verified computed hover colors, underline removal, keyboard focus and focus return in Automex English and all three Infinity locales at desktop and phone widths using a six-image fixture.

## 2026-12-03 · FE-06.6 · Automex About mockup

- Prepared one responsive [Automex English About concept](../../designs/public-website/automex/about/about-concept.html) for [FE-06.6](../../plans/frontend/v1-development.md#fe-066--design-the-automex-about-page). Adapted the published About copy into the introduction, project approach and post-launch support sections. Used the existing Home hero artwork and software illustration, and matched the published Home quote copy and footer.
- Verified the local HTML with Playwright and Chromium from 320 to 1920 px, including the navigation breakpoint, image decoding, section and quote destinations, visible keyboard focus, and mobile menu dismissal. Reviewed full-page phone and desktop captures. Awaiting Owner review before route implementation or Infinity design.

## 2026-12-03 · FE-06.7 · Shared About page

- Applied the [approved About design](../../plans/frontend/v1-development.md#fe-067--implement-the-approved-about-page-on-both-sites) on both brands. The layout preserves Wagtail’s published copy and adds localized approach cards. Each brand uses its existing Home hero and software artwork, localized Home quote panel, and shared site header and footer.
- Both Astro checks and production builds passed on Node 24. Chromium checked the four CMS-backed About routes at 320, 390, 640, 768, 1024, 1440 and 1920 px. Verified image decoding, typography, focus, mobile menu, section link, language switching, mirrored layout and card order in Dari and Pashto, and Home quote and footer parity. Reviewed desktop and phone captures. A compiled fixture checked empty copy, missing Home quote data and additional editorial content.
- Production deployment remains pending.

## 2026-12-03 · FE-07.1 · Automex Contact mockup

- Prepared one [Contact and quote form concept](../../designs/public-website/automex/contact/contact-concept.html) for [FE-07.1](../../plans/frontend/v1-development.md#fe-071--design-the-automex-contact-and-quote-form). Used the published Automex contact details and follow-up guidance, Home artwork and footer, and the planned required and optional fields. The preview supports a direct visit, sample SEO preselection and a simulated confirmation.
- Playwright and Chromium checked nine widths from 320 to 1920 px. Verified the country list, mobile menu, focus, stale selection, field errors, retention of entered values after validation, simulated confirmation and reset. Confirmed the preview makes no submission request. Reviewed desktop and mobile captures.
- Awaiting Owner review before building the public form or adapting the layout for Infinity.
