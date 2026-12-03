# v1 frontend development plan

**Status** FE-01, FE-03, FE-04, and the FE-05 Services directory, service detail, and capability templates are implemented for both public sites. FE-05 still tracks published video and Wagtail publication checks. The running Home pages are the design reference for new frontend work.

Build two independently deployable Astro sites. Automex serves international clients in English at `automex.tech`. Infinity serves Afghanistan at `infinity-solutions.pro` in Dari, Pashto, and English, with Dari as the default. Both sites use the shared Django API and their own brand kits.

**Inputs** [v1 requirements](../../requirements/WEBSITE-REQUIREMENTS.md) · [Agent guide](../../AGENTS.md) · [Project structure](../../tech-stack/PROJECT-STRUCTURE.md) · [Frontend API integration guide](../../packages/api-contract/FRONTEND-INTEGRATION.md) · [Public design inventory](../../designs/public-website/README.md) · [Brand styling and CSS Modules](../../brand-kit/CSS-MODULES.md) · [Backend v1 plan](../backend/v1-development.md)

Start FE-01 and design preparation alongside BE-01. Use the shared API fixtures to develop public UI while endpoints are being built. Complete integration checks against the shared backend in staging. As development starts, record the date, step ID, status, checks, and unresolved work in `progress/frontend/v1-development.md` using the [frontend progress format](../../progress/frontend/README.md). Update each step's status after its acceptance checks.

For new public UI, use the [Home design patterns](../../designs/public-website/README.md#reuse-the-home-design-patterns) and [shared component conventions](../../brand-kit/CSS-MODULES.md#reuse-shared-components). Reuse the standard layout, then add the renderer for the relevant API page type. Keep the applicable desktop, mobile, and locale review states in FE-02.

## 1. FE-01 — Set up the two frontend apps

**Status** Complete and ready for review. **Requirements** §1, API-01, OPS-01. **Depends on** BE-01 for agreed fixtures and local API configuration.

Set up the Astro workspace, separate app builds and runtime configurations, shared `packages/ui`, and TypeScript types in `packages/api-contract`. Keep backend credentials in server-only configuration. Use the selected stack and repository layout.

**Acceptance checks**

- Build and run each app independently with its own site URL and API configuration. Confirm an Automex release can be prepared without using Infinity's build or credentials.
- Check representative content and inquiry success and error fixtures against the shared types. Inspect browser assets and requests to confirm they contain no backend credential or private API URL.

### FE-01.1 — Create the frontend directory structure

**Status** Complete. **Scope** Automex English, Infinity Dari, Pashto, and English, and their shared UI. **Requirements** [§1, API-01, OPS-01](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Project structure](../../tech-stack/PROJECT-STRUCTURE.md) and the existing [API contract](../../packages/api-contract/README.md).

Create the documented app and shared UI directories with empty `.gitkeep` files in each leaf so Git records the structure. Workspace manifests, dependencies, runtime configuration, and application implementation belong to later FE-01 work.

**Acceptance checks**

- Both app trees include the documented folders for public assets, tests, routes, components, layouts, locale messages, fonts, styles, and server code. The shared UI tree includes navigation, cards, media, and forms.
- The change contains only empty directory markers and the plan and progress records.

### FE-01.2 — Initialize both Astro apps and verify API access

**Status** Complete and ready for review. **Scope** Automex English, Infinity Dari, Pashto, and English, and their shared packages. **Requirements** [§1, API-01, OPS-01](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Frontend setup](../../apps/README.md), [selected stack](../../tech-stack/README.md), [API integration guide](../../packages/api-contract/FRONTEND-INTEGRATION.md), and [private staging listener](../../operations/RUNBOOK.md#automex-vps-staging-instance).

Initialize the Node 24 npm workspace, Astro server builds, TypeScript checks, shared packages, and app-specific ports, site origins, and server-only API settings. Use a minimal root page to exercise each scaffold. Connect to the hosted backend through its existing private HTTPS listener. FE-03 owns localized routing and layout, and FE-04 owns the designed Home pages. Pause for review after publishing this step.

**Acceptance checks**

- Install from the workspace lockfile, type-check both apps, and build and start both standalone apps independently. Confirm the browser-facing page and client output omit backend credentials and the API origin.
- Compare representative content and inquiry fixtures with shared types. Read site settings and Home for Automex English and all three Infinity locales through the published-content API. Record any missing published content or environment limitation.

### FE-01.3 — Verify local frontends against the private staging API

**Status** Complete. **Scope** Automex English and Infinity Dari, Pashto and English. **Requirements** [API-01 and OPS-01](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-01.2 and the private listener under BE-11. Use a local Unix socket relay over the existing SSH account and verify the VPS certificate. Allow the local Astro servers to configure a longer request timeout for the relay. Check the existing timeout default, the two independent token scopes, and published Home rendering on both loopback servers.

### FE-01.4 — Document frontend development and testing

**Status** Complete. **Scope** Both Astro apps and their shared packages. **Requirements** [API-01 and OPS-01](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-01.2, FE-01.3, FE-03 and FE-04. Update the [frontend setup guide](../../apps/README.md) with the implemented features, project entry points, local Django setup, and authorized private staging workflow. Verify repository links and the documented relay and credential selection with no secret output.

## 2. FE-02 — Prepare the public design references

**Status** In progress. **Requirements** §1, SVC-01–SVC-04, ADM-04–ADM-05, INQ-01–INQ-03. **Depends on** The public design inventory and both brand kits.

Use the existing [Automex and Infinity desktop and mobile Home references](../../designs/public-website/README.md#current-home-assets) as the starting point. For each UI step, confirm its reference covers the page and required states. Prepare missing references in the documented page folders before implementing the affected UI. Register any new page or state, such as temporary service unavailability, in the inventory first and follow the user's review sequence. Reuse service, capability, and case study templates when they cover the variation.

**Acceptance checks**

- Link the references used for Home sections, shared navigation, service and capability variants, Work, company pages, quote forms, and error states. Record which pieces reuse an existing reference and which still need review.
- Review desktop and mobile layouts. Check Dari and Pashto for RTL reading order, mixed-direction text, and wrapping. Check Infinity's English layout in LTR. Record and resolve layout issues before implementing the affected page.

### FE-02.1 — Design the Home Services section

**Status** Complete and ready for design review. **Scope** Automex in English and Infinity in Dari. **Requirements** [§1, SVC-01, ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Home heroes and public design guide](../../designs/public-website/README.md#current-home-assets), [brand kits](../../brand-kit/BRAND-GUIDELINES.md), and [service catalogues](../../services/).

Show the six service categories with a short summary and a direct link for each. Include a secondary link to the localized Services directory. Follow each hero’s typography, palette, and spacing. Keep Cybersecurity copy at the category level while its specific offerings are pending confirmation.

**Acceptance check** Save and open one 1440 px desktop PNG and one 390 px mobile PNG for each brand using the Home naming convention. Check the six categories, readable text, contrast, touch target sizes, wrapping, and clipping. Check that Infinity starts on the right and that its arrows point in the RTL reading direction. Link the exports in the public design inventory.

**Review files** [Automex and Infinity Services mockups](../../designs/public-website/README.md#services-section) · [Verification record](../../progress/frontend/v1-development.md#2026-11-30--fe-021--complete)

### FE-02.2 — Design the Home quote section and shared footer

**Status** Complete and ready for design review. **Scope** Automex English and Infinity Dari, Pashto, and English. **Requirements** [§1, ADM-04, ADM-05, INQ-01](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Home design inventory](../../designs/public-website/README.md#current-home-assets), [brand kits](../../brand-kit/BRAND-GUIDELINES.md), and [locale route map](../../tech-stack/PROJECT-STRUCTURE.md#frontend-pages-and-routes).

Continue from the existing Home hero and Services sections. Design a Home quote action leading to the localized Contact page and a footer that can serve as the common layout reference. Use each brand's approved logo and fonts and proposed navigation labels for review. Include Privacy and leave space for CMS navigation to vary by publication. Keep the quote form with the separate Contact page design. Review the Home closing sections before moving on to other public page references.

**Acceptance checks**

- Export a 1440 px desktop and 390 px mobile PNG for each section in all four brand and locale combinations. Link every review image from the design inventory.
- Verify wrapping, contrast, keyboard order, touch targets, localized link destinations, and arrow direction. Verify Dari and Pashto in RTL and Infinity English in LTR. Open the exports to check the final composition and logos.

**Review files** [Home quote and footer mockups](../../designs/public-website/README.md#quote-section-and-footer).

### FE-02.3 — Design mobile navigation and Infinity's language switcher

**Status** Complete and ready for design review. **Scope** Mobile menus for Automex English and Infinity Dari, Pashto, and English. Infinity language switcher states on desktop and mobile. **Requirements** [§1, ADM-05, API-01](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Home header mockups](../../designs/public-website/README.md#current-home-assets), [brand kits](../../brand-kit/BRAND-GUIDELINES.md), and [published locale alternates](../../packages/api-contract/FRONTEND-INTEGRATION.md#4-settings-localization-and-seo).

Keep the current logo and header controls. Open the mobile navigation below the header, mark the current page, and include the localized quote action. Use a separate language disclosure for Infinity. Show the selected language in its own script and link each available alternative to the exact published counterpart. Omit missing translations and hide the language control when there are no alternatives. Review these references before starting FE-03 implementation.

**Acceptance checks**

- Export 390 px mobile menu references for all four brand and locale combinations. Export Infinity switcher references at 390 px and 1440 px for each locale. Open and index every PNG.
- Check keyboard entry, Tab and Escape, focus return, switching between controls, outside dismissal, 44 px touch targets, and RTL versus LTR. Verify sample alternate URLs, missing translations, and no-alternative behavior in a local prototype.

**Review files** [Mobile menu and language switcher mockups](../../designs/public-website/README.md#mobile-menu-and-infinity-language-switcher). Infinity's standalone Pashto and English Home hero and Services references and the other public page designs remain open under FE-02.

### FE-02.4 — Design the Services directory

**Status** Approved on 2026-12-01. **Scope** Automex English and Infinity Dari, Pashto, and English. **Requirements** [SVC-01 and ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Home design patterns](../../designs/public-website/README.md#reuse-the-home-design-patterns), the existing published Services intro and Home service cards, and FE-04.4.

Design the directory using the standard header and footer, a compact page introduction, the shared Home cards in published order, and a localized quote action. Use the existing brand assets and colors. Save the desktop and mobile references in each brand's Services folder. Review the [Services directory mockups](../../designs/public-website/README.md#services-directory-mockups) before implementing the directory in FE-05.

**Acceptance checks**

- Verify the published intro, card copy, order, service links, and Contact destination for all four brand and language combinations.
- Review desktop and mobile PNGs for both brands and each Infinity language. Check RTL direction, keyboard focus in the design prototype, and grid changes at the Home breakpoints.

### FE-02.5 — Refresh the Services directory concept

**Status** Owner approved the verified mockup on 2026-12-03. **Scope** Automex English and Infinity Dari, Pashto and English. **Requirements** [SVC-01](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). **Design references** FE-04.8 Home and FE-05.14–15 service details.

1. Prepare one responsive HTML concept in the [directory inventory](../../designs/public-website/README.md#services-directory-mockups). Use the compact header and a three-panel service-art hero. Give the directory six cards in Home order, local descriptions, service links and available video actions, followed by the Home quote panel and footer.
2. Check the four localized views at desktop and phone sizes, including RTL order, focus, navigation and deferred media. Present the design to the Owner. The existing directory remains the implemented reference until approval.

### FE-02.6 — Design the Work directory

**Status** Layered mockup approved by the Owner on 2026-12-03. **Scope** Automex English and Infinity Dari, Pashto and English. **Requirements** [public Work routes and ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **References** FE-04.5 Home Featured Work cards, FE-02.5 Services directory shell and the [public design inventory](../../designs/public-website/README.md#page-inventory).

1. Prepare one responsive HTML review file for the four brand and locale combinations. Use the published IntelliCart and Job Prep Home covers, titles, demo labels, summaries and links. Carry the compact header, Home quote and footer into the design.
2. Check desktop and mobile presentation, keyboard links, language switching, RTL order and local-script typography. Present the mockup for Owner review before FE-06 implementation.

**Card revision for review.** Keep the two-card directory composition. Pair each published cover with two complementary project illustrations in a layered hero-style composition. Check image visibility, responsive framing, RTL mirroring and the existing case study links in all four views. The Owner approved reuse of the supporting artwork on Home and Work.

## 3. FE-03 — Build the shared layout and locale routing

**Status** Complete and ready for implementation review. The Owner approved the FE-02.3 navigation designs. **Requirements** §1, ADM-05, API-01, API-02. **Depends on** FE-01, the [approved Home navigation and footer references](../../designs/public-website/README.md#current-home-assets), and BE-05 for content and locale resolution.

Build each brand's header, responsive menu, footer, and site layout. Load the brand tokens, licensed fonts, appropriate logos, favicon, and touch icon. Keep reusable components styled with CSS Modules and logical properties. Use CMS navigation links and frontend message files for interface labels. Build Infinity's switcher from the current page's published alternatives.

Add locale routing and a shared foundation that can render a published page title and available introductory content inside the layout. Use a simple localized error state for missing content or upstream failure. Proxy the CMS logo through the site's authorized image route and show the brand-kit logo as the fallback. FE-04 through FE-08 cover the designed page bodies, full media support, and launch SEO and error states.

**Acceptance checks**

- Verify Automex root redirects to `/en/` and Infinity root redirects to `/prs/`. Check Infinity `/prs/`, `/ps/`, and `/en/` for document language, direction, and fonts. A missing translation stays out of the switcher and returns 404 at its direct URL.
- Operate menus, switcher, and skip link by keyboard at mobile and desktop widths. Check visible focus, closing behavior, contact text direction, logo treatment, and live same-site links.

**Review** [FE-03 verification record](../../progress/frontend/v1-development.md#2026-12-01--fe-03--complete-and-ready-for-review).

**FE-03.1 — Public link styling.** Replace hover-only link underlines with brand-color text on both sites. Mark the current route in desktop and mobile header navigation with brand-colored text and retain `aria-current`. Use a lighter Automex red on the dark Home header and retain visible keyboard focus. Verify Home, interior routes, and the three Infinity locales.

### FE-03.2 — Refine the shared public footer

**Status** Reverted after Owner review. Keep the previous footer structure. **Scope** Automex English and Infinity Dari, Pashto, and English. **Requirements** [ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Home footer designs](../../designs/public-website/README.md#quote-section-and-footer) and the brand kits.

The reviewed redesign grouped identity, navigation, and contact in separate columns. The restored footer groups contact with the brand identity, places the published navigation beside it on desktop, and keeps Privacy and copyright in the lower row. Use that structure for future page designs.

**Acceptance checks**

- Verify mobile, tablet, and desktop layouts, including right-to-left order, keyboard focus, long contact strings, the published destinations, and the layout with optional groups absent.

## 4. FE-04 — Build both Home pages

**Status** Complete and ready for review. **Requirements** §1, ADM-02–ADM-05, SVC-01, API-01. **Scope** Automex English and Infinity Dari, Pashto, and English. **Depends on** FE-03, the [Home mockups and brand artwork](../../designs/public-website/README.md#current-home-assets), and BE-05.

Build the Hero, Services, Featured Work, and Contact sections with the supplied hero artwork and brand styling. Render published copy, actions, and approved media. Populate Services and Featured Work from live records in the active locale.

Keep the shared header and footer. Adapt Infinity's Dari design to Pashto and English using their own direction and fonts. Use the supplied hero artwork when no hero media is published. Reuse the Home card layout for Featured Work, which appears only when its published list contains a case study. Use same-origin media for the published placements. Verify against published Wagtail data and use a local copy of its public API responses for review when the private API is reachable only from the VPS. Leave hosted content and services in place during verification.

**Acceptance checks**

- Compare each brand's hero and header with its desktop and mobile references. Confirm its primary action opens the localized Contact page and its service cards open the intended live service pages.
- Verify Home images render without visible captions in all four brand and locale combinations. Check image alternatives, demo labels in case study titles, and video captions.
- Verify draft, publish, and unpublish behavior using disposable test content. The current page stays visible during review, then shows the published update without a frontend release. Featured Work appears when a case study is live in that locale and disappears after the last one is unpublished. Keep joint hosted publication verification in FE-11.

**Review** [FE-04 verification and local preview links](../../progress/frontend/v1-development.md#2026-12-01--fe-04--complete-and-ready-for-review).

### FE-04.1 — Refine responsive scale on both sites

**Status** Complete and ready for review. **Requirements** [§1, ADM-04–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** The Home pages, shared navigation and footer, and existing published-page layout for Automex English and Infinity Dari, Pashto, and English. Use the existing [Home design references](../../designs/public-website/README.md#current-home-assets).

Use fluid gutters, capped content widths, and smaller headings, artwork, and section spacing. Keep comfortable body text and 44 px controls. Adapt the grid and navigation to each viewport while retaining browser zoom and both reading directions.

**Acceptance checks**

- Verify phone, tablet, laptop, desktop, and ultrawide sizes in all four locales. Check the Home and shared page layouts for overflow, usable navigation and keyboard focus, and the service grid's responsive column changes.

### FE-04.2 — Refine the Automex Home hero and header

**Status** Complete and ready for review. **Requirements** [§1, ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** Automex English Home. **Depends on** FE-04.1, the [Home artwork and design](../../designs/public-website/README.md#current-home-assets), and the [Automex brand kit](../../brand-kit/automex/BRAND-GUIDELINES.md).

Extend the hero background to both viewport edges and behind the translucent header. Use the white treatment of the Automex logo. Fill the initial viewport where the copy, actions, and artwork fit, and let the hero grow when they need more room. Improve headline wrapping, the summary measure, and the spacing between actions while rendering the published Wagtail copy and media.

**Acceptance checks**

- Verify the full-width hero, white logo, and readable copy and actions at phone, tablet, laptop, desktop, and ultrawide sizes, including short viewports.
- Exercise keyboard navigation and mobile menu dismissal, check the published hero actions and media, and verify that the standard header still renders on Automex interior pages and on Infinity.

**Mobile review refinement.** Center the Automex hero copy and keep its actions in one centered row below 768 px. Give the copy side gutters and balance the headline. Size each button to its label and wrap long labels within the available width. Omit the Automex eyebrow at every width and confirm that the full headline is white. Verify at 320 px, with longer action labels, and across the mobile-to-desktop breakpoint.

**Header review refinement.** Refine the Automex Home header against the hero backdrop and position the mobile navigation as a dropdown beneath the hamburger. Group the CMS links above the quote action with a visible divider when both are present. Reuse the [mobile navigation design and disclosure](../../designs/public-website/README.md#mobile-menu-and-infinity-language-switcher) and the published links required by ADM-05. Verify pointer and keyboard operation, scrolling on short screens, and the standard headers on both sites.

Show the desktop Automex Home quote action as white text and an arrow over the header backdrop. Verify that it has no background or border at rest and on hover and retains the 44 px target and visible keyboard focus.

Remove the Automex Home header's outer rule and blend the blurred backdrop into the hero. Verify all four outer edges of the header and hero at phone and desktop widths.

### FE-04.3 — Adapt the Home hero and header for Infinity

**Status** Complete and ready for review. **Requirements** [§1, ADM-04–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** Infinity Home in Dari, Pashto, and English, Infinity English typography, and the public style guide for both brands. **Depends on** FE-04.2 and the [Infinity design and artwork](../../designs/public-website/README.md#current-home-assets).

Reuse the full-width Automex Home layout, translucent header, desktop quote link, and mobile dropdown. Apply Infinity's ice and blue colors and published logo and artwork. Reduce the headline and artwork scale, center mobile copy and actions, and preserve the locale switcher and natural RTL order. Use the shared English typefaces and remove eyebrows from public page designs.

**Acceptance checks**

- Check all three Infinity Home locales from narrow phones to ultrawide desktops. Verify orientation, font loading, heading and artwork scale, both hero actions, and the absence of eyebrows.
- Verify keyboard access, menu and language switcher dismissal, the localized quote link, and the unchanged Automex Home layout.

**Scale review refinement.** Increase the Infinity Home headline and artwork slightly at mobile and desktop widths. Compare against the previous build and check the three locales, the mobile action row, and the Automex layout.

**Header review refinement.** Remove the Infinity Home header's bottom rule, blend the logo's white backing into the light header, and use a text-and-icon language trigger with no fill or border. Verify the result in all three locales, including keyboard access to the language options.

### FE-04.4 — Refine the Automex Home services section

**Status** Complete and ready for review. **Requirements** [SVC-01, ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** Automex English Home. **Depends on** the [Home Services reference](../../designs/public-website/README.md#services-section), the [Automex brand kit](../../brand-kit/automex/BRAND-GUIDELINES.md), and FE-04.

Use the Automex navy, red, and mist palette to refine the spacing and surfaces of the service cards. Remove borders from the cards, icon tiles, and card arrows. Use a text-and-arrow link for the directory. Keep the published service content and destinations in the responsive grid.

**Acceptance checks**

- Verify the borderless controls, responsive grid, and all seven published destinations by keyboard at mobile and desktop widths. Check the Infinity Home services styles for regressions.

**Infinity follow-up.** Reuse the borderless Services cards and directory link in Infinity's blue palette. Replace the dot above the Services title with the shared horizontal dash. Verify all three Infinity locales, including arrow direction and card order in Dari and Pashto.

**Card review refinement.** Keep Infinity's original blue-to-white card background. Remove the title underline on service card hover and keyboard focus for both brands. Retain the arrow and shadow feedback and visible focus outline.

### FE-04.5 — Refine the Automex Home Featured Work cards

**Status** Complete and ready for review. **Requirements** [ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** Automex English Home. **Depends on** FE-04.4, the [Featured Work design direction](../../designs/public-website/README.md#services-section), and the [Automex brand kit](../../brand-kit/automex/BRAND-GUIDELINES.md).

Carry the Services card surfaces and interaction styling into Featured Work. Remove the card and arrow borders and use the same text-and-arrow treatment for the section link. Use the shared soft shadows and brand-color arrow feedback. Preserve published covers, copy, and case study destinations.

**Acceptance checks**

- Verify card and arrow borders, hover, keyboard focus, published links, and the mobile stack. Confirm that Infinity retains its Featured Work appearance.

**Infinity follow-up.** Apply the shared Featured Work card and link styling to Dari, Pashto, and English. Retain Infinity's original card gradient and replace the title dot with a cyan dash. Verify arrow direction and case study links in all three locales.

### FE-04.6 — Refine the Infinity Home quote section

**Status** Complete and ready for review. **Requirements** [ADM-04, INQ-01](../../requirements/WEBSITE-REQUIREMENTS.md). **Scope** Infinity Home in Dari, Pashto, and English. **Depends on** the [Home quote references](../../designs/public-website/README.md#quote-section-and-footer) and FE-04.

Replace the title dot with a cyan dash and fit the published quote heading on one line at supported mobile and desktop widths. Allow longer copy to wrap naturally. Hide the background motif on phones so the text and quote button remain the focus.

**Acceptance checks**

- Verify the heading in all three Infinity locales at widths down to 320 px, and check the quote button's hover, keyboard focus, and Contact destination. Confirm the Automex quote section still renders after the shared dash styling change.

### FE-04.7 — Document the Home design patterns and frontend handoff

**Status** Complete. **Scope** Documentation for both brands and all supported locales. **Requirements** [SVC-01, ADM-04–ADM-05, and v1 acceptance](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-01.4 and the FE-03 and FE-04 review work.

Record which Home patterns to reuse, how the same Astro components and styles serve both brands, and how to review future pages against published content. Reconcile the route and component map with the actual workspace. Verify the running previews and record outstanding design and implementation work.

**Acceptance checks**

- Confirm all four preview URLs render the Home sections with the expected text direction. Check links in the changed guides and distinguish existing components and reviewed Home states from planned interior templates.

### FE-04.8 — Apply the service showcase design to both Home pages

**Status** Verified and deployed to both public frontends. Used the [service detail design](../../designs/public-website/README.md#automex-service-detail-prototype) for Home in Automex English and Infinity Dari, Pashto, and English under [HOME-01](../../requirements/WEBSITE-REQUIREMENTS.md#1-purpose-and-markets). See the [release verification](../../progress/frontend/v1-development.md#2026-12-02--fe-048--shared-home-layout-deployed).

1. Reuse the compact header and centered hero, with each brand’s Home copy, actions and artwork. Keep the Services directory and in-page Home service discovery available.
2. Reuse the capability card structure and styling. Use service artwork or approved service media and a four-row desktop arrangement for six categories. Retain editorial order on smaller screens and mirror the layout for Dari and Pashto.
3. Verify navigation, card links, deferred video playback, RTL and LTR at phone and desktop widths. Compare Featured Work, the quote section and footer with the existing pages.

## 5. FE-05 — Build Services, capability pages, and media

**Status** In progress. **Requirements** SVC-01–SVC-04, ADM-01–ADM-04, API-01. **Depends on** FE-03, the FE-04.7 Home patterns, service and capability references from FE-02, and BE-04–BE-05.

Build a directory and reusable main-service template for Website & Web Services, Software Development, Mobile App Development, AI & Automation, Digital Marketing & SEO, and Cybersecurity. Extend the existing localized route to render the `services`, `service`, and `capability` variants. Reuse the Home section headings, link and card styles, and media renderer where they fit. Show capability summaries on each parent page, then full details, approved media, and a quote action on the capability page. Serve media through each site's same-domain route with posters, captions, and video seeking.

### FE-05.1 — Implement the Services directory

**Status** Complete and ready for Owner review. See the [verification record](../../progress/frontend/v1-development.md#2026-12-01--fe-051--implemented-the-services-directory). The [approved directory](../../designs/public-website/README.md#services-directory-mockups) covers Automex English and Infinity Dari, Pashto, and English using [SVC-01 and ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md) and the [published content API](../../packages/api-contract/FRONTEND-INTEGRATION.md). Render the directory title, intro, and ordered service list from the Services page. Reuse the Home grid and use the same-locale published Home Contact section for the shared quote panel. Keep the directory usable if that optional section cannot be loaded. Preserve the existing service and capability page routes for their later template work.

**Acceptance checks** Verify published copy, service order and links, and the quote destination in all four previews. Check keyboard navigation, responsive grid columns, and RTL direction. Verify the Home cards and quote panel after extraction and run both frontend builds and checks.

### FE-05.2 — Implement service and capability pages

**Status** Implemented and ready for Owner review. See the [verification record](../../progress/frontend/v1-development.md#2026-12-01--fe-052--implemented-service-and-capability-pages). The Owner approved the directory and authorized service and capability implementation. Covers Automex English and Infinity Dari, Pashto, and English under [SVC-01 through SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). Reuses the standard shell, headings, cards, media, and quote panel using the [detail layout reference](../../designs/public-website/README.md#service-and-capability-layouts) and the [published API](../../packages/api-contract/FRONTEND-INTEGRATION.md#3-resolve-and-render-pages).

Render the service goal, sanitized rich text, approved featured video, and ordered capability links. Render the capability summary, rich text, and approved demo groups. Hide empty media sections. Both pages link to Contact with the current canonical path and stable selection values. FE-07 owns applying that selection in the form.

**Acceptance checks** Follow directory, capability, demo, and Contact links in the running locales. Verify videos and images through the existing same-origin media route. Check mobile and desktop layout, keyboard use, translated links, and RTL order. If published content lacks an example, use a fixture to exercise the matching frontend state and record the live gap.

### FE-05.3 — Redesign service and capability pages

**Status** Implemented and ready for Owner review. The Owner deployed [BE-05.1](../backend/v1-development.md#be-051--prepare-content-and-media-for-the-service-redesign). Covers both brands and all their locales under [SVC-02 through SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). Uses Home as the design reference for the full-width video, image, and branded fallback heroes. The overview leads into full capability sections in editorial order, with split or stacked layouts according to the content. Each section links to a capability page with its own hero and approved gallery. See the [layout reference](../../designs/public-website/README.md#service-and-capability-layouts) and [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-053--redesigned-service-and-capability-pages).

**Acceptance checks** Review media and fallback heroes, long content, responsive sections, gallery and video playback, RTL, and keyboard use in the four running previews.

### FE-05.4 — Prototype the service detail redesign

**Status** Ready for Owner review. The [single HTML review file](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html) covers Automex English Digital Marketing & SEO. It uses a centered filmstrip, the published overview, eight capability sections, work examples and a local project brief. Review the composition and copy on desktop and mobile before adapting the design to Astro or other locales.

**Reference and content revision** Compare SVC-01–04 with the English service rendered by the running Automex preview. Preserve the goal, overview, capability order, descriptions and gallery destinations. Use the reference designs’ centered headline, layered media and mixed column widths to organize the longer page. Grouping, topic filters and schematic illustrations belong to the design proposal.

**Acceptance checks** Open the file directly and compare the rendered copy with the published service. Check desktop and mobile reading order, native video playback and seeking, topic filtering, expanded scope, gallery links, local quote preview and keyboard focus.

### FE-05.5 — Implement the Automex Digital Marketing & SEO design

**Status** Implemented and ready for Owner review. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-055--implemented-the-automex-digital-marketing-design). **Scope** The Automex English service page selected by the published `digital-marketing` service key. **Requirements** [SVC-01–SVC-04 and ADM-04–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-05.4 and the [published content and media contract](../../packages/api-contract/FRONTEND-INTEGRATION.md#3-resolve-and-render-pages). The Owner authorized implementation from the [HTML design](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html).

Build the centered hero and filmstrip, split overview, filterable capability cards, work examples and closing quote action in Astro. Reuse the shared site header and footer, approved same-origin media, and the existing Contact destination with service and source preselection. Feed the layout from the published Wagtail page. Keep capability order and links from the API, handle newly published and media-free capabilities, and use brand artwork when the hero has no published asset. Keep the capability detail templates and Infinity on their existing renderers.

**Acceptance checks** Compare desktop and mobile with the HTML design. Verify published copy and ordering, filter and scope controls, images and playable videos, dialog focus and dismissal, work and quote destinations, media-free states, and continued rendering on other routes. Run both workspace checks and builds and record the verification environment.

### FE-05.6 — Improve Automex marketing video loading and reuse the Home quote section

**Status** Implemented and verified in the local preview. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-056--automex-video-posters-and-home-quote-section). **Scope** Automex English Digital Marketing & SEO. **Requirements** [SVC-03, SVC-04 and ADM-04–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-05.5, the shared Home quote section, and the published media contract.

Create lightweight landscape and portrait fallback posters. Prefer the approved video’s Wagtail poster where available. Remove background video downloads and frame extraction. Start the selected video on the preview action through the existing media route. Reuse the actual Home quote section and shared footer, retain the compact page header, and preserve the service selection for the Contact link.

**Acceptance checks** Verify both posters, optional Wagtail poster precedence and captions, no video requests before interaction, playback and byte ranges, the Home quote section with its Contact query, shared footer, and desktop and mobile layouts. Run both app checks and builds for the shared components.

### FE-05.7 — Prototype an Automex capability detail page

**Status** Approved by the Owner. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-057--automex-seo-capability-mockup). Use [SEO under Digital Marketing](../../designs/public-website/automex/services/digital-marketing/seo/capability-detail-concept.html) as the English example of the existing capability route. [SVC-02–SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages) govern the scope, approved media groups and contextual quote. Use the [service prototype](../../designs/public-website/automex/services/digital-marketing/service-detail-concept.html), the Home quote and footer, and the published English SEO content as references.

1. Produce one HTML review file with a compact header, parent link, capability scope, illustrated and video examples, and the shared Home closing treatment.
2. Check the file directly on desktop and mobile, including keyboard navigation, on-demand media and the service and capability carried into Contact. Present the design for Owner review before any Astro implementation.

**Owner review revision** Rework the same HTML file around the service detail mockup’s inset header, on-page navigation, centered two-color headline, pill actions and layered media. Carry its editorial layout into the scope and gallery. Verify the revised opening on desktop and mobile, its section links, keyboard controls and on-demand examples before returning the mockup for review.

### FE-05.8 — Implement the approved Automex capability layout

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-058--implemented-the-automex-capability-layout). Apply the [approved SEO concept](../../designs/public-website/automex/services/digital-marketing/seo/capability-detail-concept.html) across published Automex English capabilities under [SVC-02–SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). Use the existing scoped page and media contract, compact header, Home quote and site footer.

1. Adapt the centered hero, section navigation, scope and alternating work examples to published capability content across service families. Use Home artwork for capabilities without eligible hero or demo media.
2. Honor published posters and captions. Use existing portrait and landscape fallbacks and start the selected video on interaction. Carry the service, capability and source to Contact.
3. Compare the published SEO example to the approved design. Check other capability types, mixed and missing media, desktop and mobile navigation, keyboard focus, video requests and playback, the Home closing components and Infinity’s existing routes.

### FE-05.9 — Use service artwork for Automex fallback heroes

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-059--automex-service-fallback-heroes). Under [SVC-03](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages), use one matching fallback image in each English Automex service family. Keep published hero priority and main service featured video support. Use service artwork on a capability without a published hero. Keep approved demos in the gallery.

1. Reuse the existing Web Services and Digital Marketing service images. Create equivalent artwork for Software, Mobile, AI & Automation and Cybersecurity. Ship compressed WebP variants with the Automex app.
2. Check all six keys and published media priority. Verify image requests, desktop and mobile framing, gallery playback and related routes in the local preview or isolated build.

### FE-05.10 — Restructure Automex marketing capability cards

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-0510--marketing-capability-rows). Under [SVC-02](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages), adapt the Automex English marketing catalog using the existing service page’s imagery, illustration styles and media viewer.

1. Lay out the eight published entries in five rows in CMS order. Use compact text for the stacked pair, published summaries on larger cards, and a single column on phones.
2. Link every card to its detail page and show a play action only for a scoped published video. Use a static image or illustration on the card. Retain the topic filters, work examples and Home quote.
3. Verify desktop placement, mobile order, image-only and video states, keyboard playback and focus return, and the existing closing sections.

### FE-05.11 — Refine the Automex marketing catalog spacing

**Status** Implemented and verified locally. Applied the Owner’s spacing revision to the existing [five-row design](#fe-0510--restructure-automex-marketing-capability-cards) for Automex English under [SVC-02](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages).

1. Remove the topic selector and its filtering logic. Set responsive spacing between the heading and cards, between rows, and around card content and actions.
2. Check the five desktop rows, tablet layout, mobile reading order, keyboard playback and the existing Work examples and Home quote sections.

### FE-05.12 — Separate SEO images and videos

**Status** Implemented and verified locally. Adapted the [capability design](../../designs/public-website/README.md#automex-capability-detail-prototype) on the Automex English SEO detail route under [SVC-02 through SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages).

1. Group approved work into an image gallery and a distinct video section. Preserve published captions, descriptions and order within each media type. Omit empty sections.
2. Reuse the existing preview dialog, poster selection and work navigation. Verify responsive layout, keyboard focus and on-demand video playback through the SEO route.

### FE-05.13 — Use the SEO gallery on all Automex capabilities

**Status** Implemented and verified locally. Applied the [SEO gallery design](#fe-0512--separate-seo-images-and-videos) across all six Automex English service families under [SVC-02 and SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages).

1. Render the same image and video sections through the common capability template for current and newly published pages. Keep each page’s own media, descriptions, service hero and contextual quote.
2. Verify capability routes across the service families, responsive placement, keyboard previews, deferred video loading and gallery behavior with missing media.

### FE-05.14 — Apply the Digital Marketing design to all Automex services

**Status** Implemented and verified locally. Reused the [Digital Marketing service design](../../designs/public-website/README.md#automex-service-detail-prototype) for all six Automex English service detail pages under [SVC-01–SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). The design uses the live content and media contract.

1. Generalize the compact header, three-panel hero, overview and capability catalog. Use each service’s published hero media and matching artwork fallback. Keep published capabilities in order and adapt the card rows to the number of items.
2. Use published service and capability media for work examples and on-demand playback where available. Reuse the Home quote section, contextual Contact link and shared footer.
3. Verify all six routes at desktop and phone widths. Check capability and quote links, approved media, keyboard playback, missing media and Digital Marketing’s existing layout.

### FE-05.15 — Apply the detail page designs to Infinity

**Status** Implemented and verified locally. Extended the [service](#fe-0514--apply-the-digital-marketing-design-to-all-automex-services) and [capability](#fe-0513--use-the-seo-gallery-on-all-automex-capabilities) designs to Infinity Dari, Pashto, and English under [SVC-01–SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). Use the brand kit and existing public content and media contract.

1. Share the page components while keeping brand artwork, published data, and locale labels at the app entry points. Use Infinity hero placements and service-specific Infinity fallback artwork.
2. Mirror the page grids, decorative panel placement, and navigation glyphs in RTL. Apply Infinity’s Arabic-script type and translate media and navigation controls. Retain locale switching and contextual quote actions.
3. Check desktop and mobile in all three Infinity locales, artwork and work galleries, keyboard navigation and video playback. Run both frontend checks and builds and compare the Automex detail designs.

### Remaining FE-05 acceptance checks

- Verify that reordering or unpublishing a capability in Wagtail updates its public page, links, and affected locale while the other brand remains available.
- Once Digital Marketing & SEO and Video Marketing have approved published videos, verify the featured and demo players with the real posters and captions, including mobile playback and seeking. After unpublishing an approved placement in a test environment, confirm its direct asset link stops serving.

### FE-05.16 — Implement the approved Services directory

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-03--fe-0516--shared-services-directory). **Scope** Automex English and Infinity Dari, Pashto and English. **Requirement** [SVC-01](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). Use the [approved directory design](../../designs/public-website/automex/services/services-directory-concept.html), published directory data and scoped service media.

1. Render the compact header, linked service-art hero and six-card layout through the shared directory renderer. Use each app’s service images, Home quote panel and site footer. Preserve CMS order, rich content and conditional video playback.
2. Check both Astro apps, responsive layouts, keyboard controls, media loading and RTL in the localized directory routes. Verify graceful rendering for fewer services or missing media.

## 6. FE-06 — Build Work, About, Contact content, and Privacy

**Status** Planned. **Requirements** §1, ADM-03–ADM-05, INQ-04. **Depends on** FE-03, relevant FE-02 references, and BE-05.

Build the Work directory and case study detail template, About page, Contact page content, and Privacy page. Reuse the Home Featured Work cards for summaries and the shared shell and quote action where applicable. Show approved project outcomes, images, and related services on case studies. Render each brand's approved contact information and localized privacy text. Keep the Work directory, navigation entry, and Home feature conditional on live case studies in the current locale.

**Acceptance checks**

- Publish and unpublish a first case study in one locale. Verify Work, its navigation entry, and its links appear and then disappear for that locale. Other live locales stay available.
- Verify About, Contact, and Privacy content and links in all four brand and language combinations. Check that Privacy explains inquiry use and retention and gives a working contact path.

### FE-06.1 — Show published case study galleries

**Status** Deployed and verified on both public sites. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-061--case-study-galleries-live-on-both-sites). **Requirements** §1, ADM-03–ADM-05, API-01. **Depends on** [BE-05.4](../backend/v1-development.md#be-054--include-case-study-covers-in-gallery-media).

The case study detail renders rich text and omits all published media. Add the gallery to the existing detail layout using the [shared media figure](../../packages/ui/src/media/MediaFigure.astro) and the Work Examples heading used on capability pages. Use the existing page inventory and media layout for Automex English and Infinity Dari, Pashto, and English.

Verify that the live IntelliCart and Job Prep pages each display their cover and published videos. Check media responses, video controls and playback, mobile layout, and LTR and RTL direction. Hide the gallery when no scoped media is available.

### FE-06.2 — Implement the Work directory and layered Home cards

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-03--fe-062--shared-layered-work-cards). **Scope** Automex English and Infinity Dari, Pashto and English. **Requirements** [§1 and ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). Use the [approved Work mockup](../../designs/public-website/automex/work/work-directory-concept.html) and the current published Work and Home content contract.

1. Render Work through the shared site layout with the compact header, published introduction, ordered case study links, Home quote panel and footer.
2. Share the case study cards with Home Featured Work. Use the published cover and approved supporting art for IntelliCart and Job Prep. Keep the standard card available for other case studies and incomplete media.
3. Verify both workspaces and all four locale views on desktop and phones, including case study links, keyboard access, RTL mirroring, Home quote and footer, and publication-driven visibility.

### FE-06.3 — Use published Work card images with illustration fallback

**Status** Implemented and verified locally. See the [frontend checks](../../progress/frontend/v1-development.md#2026-12-03--fe-063--published-work-images-and-illustration-fallback). **Scope** IntelliCart and Job Prep on Home and Work for Automex English and Infinity Dari, Pashto and English. **Requirement** [ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). Use the scoped case study cards from [BE-05.5](../backend/v1-development.md#be-055--expose-published-images-for-layered-work-cards) and the FE-06.2 layout.

1. Use the published supporting image pair from the case study card payload. When fewer than two images are available, render the approved illustration pair.
2. Verify the local routes and both builds. Exercise the fallback and published-image paths with a disposable fixture, including duplicate and video entries and unavailable detail responses.

### FE-06.4 — Design the Automex IntelliCart case study

**Status** Owner approved the case study and multi-image gallery mockup on 2026-12-03. **Scope** One English HTML mockup for Automex. **Requirements** [§1 and ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). Use the [Work directory reference](../../designs/public-website/automex/work/work-directory-concept.html), the published IntelliCart demo and the Home quote and footer design.

1. Register the specific route and build a [responsive concept](../../designs/public-website/automex/work/intellicart/case-study-concept.html) with the project overview, delivered workflows and published gallery. Distinguish supporting illustrations from gallery media.
2. Check desktop, phone, keyboard navigation, gallery controls and local assets. Submit the design for Owner review before changing the public route.
3. Add a review state with the cover and five illustrative images. Check thumbnail selection on desktop and phones, enlarged-image navigation and the original single-image view.

### FE-06.5 — Implement the approved case study design

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-03--fe-065--shared-case-study-detail-pages). **Scope** All published Work demos for Automex English and Infinity Dari, Pashto, and English. **Requirements** [§1 and ADM-03–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). Use the [approved concept](../../designs/public-website/automex/work/intellicart/case-study-concept.html?gallery=six#gallery) and existing [case study API](../../packages/api-contract/FRONTEND-INTEGRATION.md).

1. Use the shared detail layout with published title, summary, rich text, scoped cover and service links. Use the existing project illustrations for the IntelliCart and Job Prep workflow cards. Reuse the Home quote and site footer.
2. Use published images in order, with a single preview or selectable thumbnails and full-size navigation. Keep published video and caption tracks available through the shared player with deferred loading.
3. Verify both builds and the eight project routes locally. Check phone and desktop layouts, LTR and RTL, empty and populated media states, keyboard controls and focus return.
4. Use the brand action color for case study link and gallery hover states. Replace underlines with weight or button outlines and verify keyboard focus in both brands.

### FE-06.6 — Design the Automex About page

**Status** Owner approved the verified mockup on 2026-12-03. **Scope** One English HTML concept for Automex under [§1 and ADM-04–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). Use the public About copy, Automex’s existing brand artwork and the Home quote and footer.

1. Prepare a responsive [About concept](../../designs/public-website/automex/about/about-concept.html) with the company introduction, how projects are delivered and how Automex supports teams after launch.
2. Verify layout, artwork, links and keyboard navigation on desktop and phones. Submit the mockup for Owner review before implementing the route or adapting it for Infinity.

### FE-06.7 — Implement the approved About page on both sites

**Status** Implemented and verified locally. See the [verification record](../../progress/frontend/v1-development.md#2026-12-03--fe-067--shared-about-page). **Scope** Automex English and Infinity Dari, Pashto, and English. **Requirements** [§1 and ADM-04–ADM-05](../../requirements/WEBSITE-REQUIREMENTS.md). Use the [approved mockup](../../designs/public-website/automex/about/about-concept.html) and the existing About content and Home quote contract.

1. Use a shared About layout with published company copy, brand-specific Home and software artwork, and localized project approach cards. Reuse the compact header, Home quote panel and shared footer.
2. Check both Astro builds and the four CMS-backed previews on phones and desktops. Verify the Dari and Pashto typography and reading order, keyboard navigation, Services and Contact destinations, and graceful rendering when About copy or the Home quote is unavailable.

## 7. FE-07 — Build the localized quote form

**Status** Planned. **Requirements** SVC-04, INQ-01–INQ-04, API-01. **Depends on** FE-05 for source links, FE-06 for the Contact page, relevant FE-02 form states, and BE-08–BE-09 for integration.

Support direct visits and service or capability preselection using `service`, `capability`, and `from`. Collect required name, email, description, and project location, with optional company and phone. Ask for the country on Automex and an Afghan province or city on Infinity. Post on the current frontend domain. Carry a submission ID through timeouts, preserve entered data on errors, and explain stale selections in the active language. Provide accessible validation, spam limits, a service error, and confirmation after the API accepts the inquiry.

**Acceptance checks**

- Submit from the SEO capability in Pashto. Confirm RTL form and messages and find the correct brand, locale, source, service, capability, and location in the Infinity inbox. Verify an Automex submission asks for country and appears in its inbox.
- Test a direct visit, stale preselection, missing required fields, cross-origin submission, throttling, and recovery from a backend timeout. Field errors are announced and valid entries stay in the form.
- Repeat an accepted request with the same ID within 24 hours and verify one inquiry, one notification job, and the same confirmation. For a changed retry, preserve the fields and allow resubmission with a fresh ID.

### FE-07.1 — Design the Automex Contact and quote form

**Status** Mockup verified locally and awaiting Owner review. **Scope** One Automex English HTML concept under [INQ-01–INQ-04](../../requirements/WEBSITE-REQUIREMENTS.md#4-shared-admin-and-inquiry-requirements). Use the published Contact guidance, the approved About layout and Home footer, and the [inquiry field contract](../../packages/api-contract/FRONTEND-INTEGRATION.md#7-create-and-submit-localized-inquiries).

1. Draw a [responsive Contact concept](../../designs/public-website/automex/contact/contact-concept.html) with contact details, project country, optional service and capability, and the Home footer.
2. Verify the direct and preselected views, keyboard navigation, field errors and simulated confirmation at phone and desktop widths. Submit for Owner review before implementing submissions or adapting the design for Infinity.

## 8. FE-08 — Finish SEO, redirects, and errors

**Status** Planned. **Requirements** §1, ADM-05, API-01–API-02. **Depends on** FE-03–FE-06, relevant FE-02 error references, and BE-05.

Add current canonicals, published language alternates, per-page metadata with locale defaults, brand social previews, sitemap, and robots rules. Map the backend's route results to their correct HTTP statuses. Localize error pages and provide a way back to Home or Services.

**Acceptance checks**

- Verify each sitemap lists only current live paths from its own domain, with published alternates. Inspect metadata on pages with and without SEO overrides. Preview, unpublished, and redirect paths stay out of the sitemap.
- Publish a slug change twice. An old URL returns a one-hop 301 to the latest live path. After unpublishing the target, the old and current URLs return a localized 404. Backend timeouts return a localized 503. Unexpected frontend failures return 500.

## 9. FE-09 — Connect private draft previews

**Status** Planned. **Requirements** ADM-01–ADM-02, ADM-08, API-01. **Depends on** FE-03–FE-06 and BE-06.

Open draft page, demo placement, or settings previews on the matching frontend and reuse the normal page layouts. Keep the grant in the server-side preview context after handoff. Request draft media through that context. Keep the preview out of navigation, indexing, and caches.

**Acceptance checks**

- Preview a draft on the correct brand and locale, including draft media and a draft navigation change. Verify the public page still shows its live revision.
- Verify an expired or wrong-brand grant is denied. A draft media URL copied to a public session fails. Preview pages and media return no-store responses.

## 10. FE-10 — Configure and rehearse independent releases

**Status** Initial public deployments verified. Independent rollback and inquiry rehearsals remain open. **Requirements** API-01, OPS-01. **Depends on** FE-01 and FE-03–FE-09 for the release candidates, plus BE-11 for shared staging.

Configure two staging services with separate build artifacts, environment settings, and host routing. Keep the previous artifact and configuration for each. Build both apps whenever shared components or contract types change. Include route and form smoke checks in each app's release procedure.

**Acceptance checks**

- Release, smoke-test, and roll back Automex, then repeat for Infinity. During each operation verify that the other site continues serving its dynamic content and can submit a test inquiry.
- Verify each frontend's environment routes to the intended brand, the shared backend remains compatible, and health probes detect a regression on the affected domain.

### FE-10.1 — Deploy both frontends on the Automex VPS account

**Status** Complete. See the [deployment record](../../progress/frontend/v1-development.md#2026-12-02--fe-101--both-public-frontends-deployed) and [DNS and retirement checks](../../progress/frontend/v1-development.md#2026-12-02--fe-101--infinity-dns-corrected-and-legacy-site-retired). The Owner authorized deployment from the shared repository for Automex English and Infinity Dari, Pashto, and English under [API-01 and OPS-01](../../requirements/WEBSITE-REQUIREMENTS.md). The Astro apps run as independent services under the `automex` VPS user and use each brand’s server-side credential through the existing private HTTPS socket. The public TLS routes serve both domains. The previous routes and Infinity landing page are archived for rollback.

**Acceptance checks** Pin the source revision and build and check both apps. Verify the root redirects, locale routes, Services and a service detail, localized direction, static assets, dynamic media, and scoped backend access. Verify public HTTPS for both domains before removing the legacy Infinity files and route. Recheck both domains after cleanup and record any deferred joint launch checks under FE-11.

### FE-10.2 — Guard local previews against an unavailable staging relay

**Status** Complete. See the [verification record](../../progress/frontend/v1-development.md#2026-12-02--fe-102--restored-local-staging-previews). Covers local Automex English and Infinity Dari, Pashto, and English under [API-01](../../requirements/WEBSITE-REQUIREMENTS.md). Both local frontends returned 503 when launched with a placeholder relay directory. The [local staging instructions](../../apps/README.md#test-with-the-private-staging-api) prompt for the real relay directory and check readiness with TLS verification before Astro starts.

**Acceptance checks** The startup instructions stop for a placeholder, missing or unhealthy relay. The active relay authenticates both brands, and both local previews render the corresponding pages over loopback.

### FE-10.3 — Deploy the marketing and capability layouts

**Status** Complete. Released both frontends under `automex` with [BE-11.10](../backend/v1-development.md#automex-vps-staging-deployment) for Automex English and Infinity Dari, Pashto, and English. Built in the workspace with the local brand kit and staged the compiled assets with Linux runtime dependencies. Verified the apps independently, switched the services one at a time, and retained the previous release for each. See the [hosted verification](../../progress/frontend/v1-development.md#2026-12-02--fe-103--marketing-and-capability-layouts-deployed).

### FE-10.4 — Release shared service and capability layouts

**Status** Complete. Deploy [FE-05.14](#fe-0514--apply-the-digital-marketing-design-to-all-automex-services) and [FE-05.15](#fe-0515--apply-the-detail-page-designs-to-infinity) with BE-11.12. Check all six listed services and a linked capability per service in each locale, published media, HTTPS and independent restart behavior. See [hosted verification](../../progress/frontend/v1-development.md#2026-12-02--fe-104--shared-service-and-capability-layouts-deployed).

## 11. FE-11 — Complete public staging acceptance

**Status** Planned. **Requirements** §6–§7, OPS-01. **Depends on** FE-03–FE-10 and the BE-11 staging environment. Run the joint checks alongside BE-12.

Run the public release checks on desktop and mobile for Automex English and Infinity Dari, Pashto, and English. Use staging fixtures until the Owner confirms production contact details, approved localized copy and privacy text, the published capabilities for each brand, especially Cybersecurity, and approved marketing media and client work. Keep the launch decision open until those approvals and the staging checks are recorded.

**Acceptance checks**

- Walk Home → Services → Digital Marketing & SEO → SEO or Video Marketing → Contact → confirmation on each brand. Verify the Pashto inbox record with the backend owner and test draft versus live behavior with a Publisher.
- Check case study visibility, mobile and keyboard use, translated copy with Dari and Pashto speakers, and actual page load and video playback from Afghanistan. Record results by site and locale in frontend progress.
- Check production content and assets against the Owner's approvals and record any launch blocker. A public release candidate passes once its acceptance evidence, independent rollback result, and required approvals are recorded.
