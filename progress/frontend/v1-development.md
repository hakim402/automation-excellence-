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

## 2026-12-01 · FE-02.2 · Complete and ready for design review

- Added 16 [Home quote and footer mockups](../../designs/public-website/README.md#quote-section-and-footer). They use the supplied logos and fonts, and each quote button points to the localized Contact page. The footer shows proposed navigation for layout review.
- Rendered the 1440 px and 390 px PNGs with a local Node and Chromium review script and opened all exports for visual review. Checked the prototypes at 1440, 768, 390, and 320 px for overflow, font loading, link destinations, arrow and reading direction, and the original logo orientation. Verified visible keyboard focus and tab order at the export widths. Link targets are at least 44 px high. The lowest checked text contrast was 5.26:1 for Automex and 6.00:1 for Infinity.
- Reviewed Dari and Pashto RTL and both English LTR layouts, including the Latin copyright line in RTL. The mockup copy awaits editorial review. Live CMS navigation and the Contact form remain implementation checks. Mobile navigation states and the other public references remain open under FE-02.

## 2026-12-01 · FE-02.3 · Complete and ready for design review

- Added and visually inspected 10 [navigation mockups](../../designs/public-website/README.md#mobile-menu-and-infinity-language-switcher). They cover the Automex English mobile menu and the Infinity mobile menu and desktop and mobile language switcher in Dari, Pashto, and English. The exports reuse the supplied hero artwork, logos, colors, and fonts.
- Rendered the PNGs with a local Node, Playwright, and Chromium prototype. Checked mobile menus at 320, 390, and 768 px and Infinity's switcher from 320 to 1440 px. Verified reading direction, logo orientation, unclipped controls, targets at least 44 px high, visible keyboard focus, Escape and focus return, outside dismissal, and switching between disclosures. The lowest checked text contrast was 5.26:1 for Automex and 5.96:1 for Infinity.
- Used API fixtures to verify exact Home and nested capability alternate URLs, omitted the missing alternate, and hid the switcher for an empty alternate list. Live CMS navigation and the Astro interactions remain FE-03 implementation and verification work. Pause for review at this checkpoint.
