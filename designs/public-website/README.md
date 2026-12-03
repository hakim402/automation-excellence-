# Automex and Infinity public website designs

Use this guide to plan, create, and save public website mockups for both brands. The [website requirements](../../requirements/WEBSITE-REQUIREMENTS.md) define the features. The [project structure](../../tech-stack/PROJECT-STRUCTURE.md) defines the public routes.

## Brand and layout direction

| Site | Design direction | Language |
|---|---|---|
| **Automex** · `automex.tech` | Use the angular artwork, bold type, and generous spacing from the current Home hero. Use navy `#0B2545` for strong surfaces and red `#C9341A` for the primary quote action. Use Space Grotesk for headings and Inter for body and controls. [Automex brand kit](../../brand-kit/automex/BRAND-GUIDELINES.md) | English, left to right. Write for international clients. |
| **Infinity** · `infinity-solutions.pro` | Use the light, open composition and glass-loop artwork from the current Home hero. Use deep blue `#243672` for headings, action blue `#1E5FA8` for buttons and links, and cyan `#3FBAEB` for accents. Use Noto Naskh Arabic for Dari and Pashto, and Space Grotesk and Inter for English. [Infinity brand kit](../../brand-kit/infinity/BRAND-GUIDELINES.md) | Design in Dari first. Review Pashto right-to-left and English left-to-right where navigation, text wrapping, media, or forms can change. Write for clients in Afghanistan. |

Use the running Home page as the reference for the implemented UI. The PNGs below document the original composition, artwork, and companion states. Use the [CSS Modules and design token guide](../../brand-kit/CSS-MODULES.md) for color roles, type, and component styling.

## Reuse the Home design patterns

Review the baseline in [Automex English](http://127.0.0.1:4341/en/) and Infinity [Dari](http://127.0.0.1:4342/prs/), [Pashto](http://127.0.0.1:4342/ps/), and [English](http://127.0.0.1:4342/en/). Use the [frontend setup guide](../../apps/README.md) when the previews are stopped.

| Pattern | Apply it to new pages |
|---|---|
| **Header and navigation** | Reuse the standard site header for interior pages. On Home, the translucent header sits over the hero, with a white Automex logo or the full-color Infinity logo. Keep the mobile dropdown, visible keyboard focus, and the language switcher's published alternatives. Mark the current route with brand-colored text and `aria-current="page"`. |
| **Page and section headings** | Start with a clear heading and use a short summary where it helps the reader. Omit eyebrows. Use the Home section heading pattern with a short red dash for Automex or cyan dash for Infinity. Match the Home type scale and keep content aligned to the shared gutters. |
| **Cards and links** | Reuse the Services and Featured Work card patterns for service, capability, or case study summaries where the content fits. Use borderless cards and icon or arrow treatments, a soft shadow, Automex's white surface, and Infinity's ice-blue-to-white gradient. Use text and an arrow for directory links. Standalone links change to the brand color on hover. Keep clear focus indicators and retain underlines on links embedded in body copy. |
| **Actions and media** | Use a filled brand action for the primary task and reuse the Home quote panel when the page leads to Contact. Keep images and video in the shared media renderer. Use published covers and alternatives, preserve demo labels, and show video captions and tracks when available. Follow the Home convention of hiding image captions on Home. |
| **Footer** | Keep the existing layout with the brand identity and contact details together, published navigation beside them on desktop, and a lower copyright and Privacy row. On smaller screens the top area stacks in reading order. |

Follow the [shared component conventions](../../brand-kit/CSS-MODULES.md#reuse-shared-components). Start with the existing layout and the closest Home pattern. Share a component and its CSS when a pattern gains a second use. Pass localized copy, links, and approved media into it from the existing API contract. Brand differences belong in tokens or narrowly scoped styles. Use the Home layout as a reference for hierarchy and spacing when an interior page requires its own content arrangement.

The shared container caps content at 76 rem and uses fluid side gutters. The Home Services grid uses one column below 600 px, two from 600 px, and three from 1024 px. Home hero copy and artwork stack below 768 px, with centered copy and a single action row that accommodates wrapping labels. Navigation switches to the mobile menu below 1024 px. Use these as reference points and test the content around each transition. Check at least 320, 390, 768, 1024, and 1440 px, plus a wide desktop when the page spans the screen. Verify keyboard access, visible focus, 44 px navigation targets, long copy and mixed direction text, and RTL order for both Dari and Pashto.

Design each new page against its applicable content and states. Record a completed desktop and mobile reference in the inventory when it exists. The remaining interior page designs and specialized states are tracked in [FE-02](../../plans/frontend/v1-development.md#2-fe-02--prepare-the-public-design-references).

Review the [Services directory mockups](#services-directory-mockups) first. The service with featured media, the service without featured media, and the capability layouts follow. Use the running Home pages to review Featured Work and the Pashto and English Home hero and Services layouts while their standalone mockups are pending.

## Page inventory

This inventory applies to both brands. Design each page for the brand's audience and published content. In the routes below, `{locale}` is `en` for Automex and `prs`, `ps`, or `en` for Infinity. The root redirects to English on Automex and Dari on Infinity.

| Page | Public route | Folder within each brand | What the mockup should show |
|---|---|---|---|
| **Home** | `/{locale}/` | `home/` | Header and hero, overview of the six services, quote call to action, and footer. Show a work section only when there is approved work to display. |
| **Services Directory** | `/{locale}/services/` | `services/` | A scannable directory of published service pages with a short explanation of each. |
| **Website & Web Services** | `/{locale}/services/web-services/` | `services/web-services/` | Main service goal, capabilities such as websites, e-commerce, and portals, and a quote action. |
| **Software Development** | `/{locale}/services/software-development/` | `services/software-development/` | Business software, integrations, and management tools organized by capability. |
| **Mobile App Development** | `/{locale}/services/mobile-development/` | `services/mobile-development/` | Mobile platforms, customer and staff use cases, and capability links. |
| **AI & Automation** | `/{locale}/services/ai-automation/` | `services/ai-automation/` | Types of work the services can automate, capability links, and a quote action. |
| **Digital Marketing & SEO** | `/{locale}/services/digital-marketing/` | `services/digital-marketing/` | Main service goal, featured video placement, and links to SEO and Video Marketing. |
| **Cybersecurity** | `/{locale}/services/cybersecurity/` | `services/cybersecurity/` | Service overview, approved capability links, and consultation action. Use redacted or clearly labeled demonstration content when needed. |
| **SEO Capability** | `/{locale}/services/digital-marketing/seo/` | `services/digital-marketing/seo/` | Detailed offering, an image or report demo where available, and a quote action preselected for SEO. |
| **Video Marketing Capability** | `/{locale}/services/digital-marketing/video-marketing/` | `services/digital-marketing/video-marketing/` | Playable demo placement, poster and supporting images, and a quote action preselected for Video Marketing. |
| **Work** | `/{locale}/work/` | `work/` | Approved case study cards and navigation. The brand shows Work after publishing its first approved case study. |
| **Case Study Detail** | `/{locale}/work/{slug}/` | `work/{slug}/` | The client's challenge, work delivered, approved media, and verified outcomes. Add the specific case study to the inventory before designing it. |
| **IntelliCart · Demo** | `/{locale}/work/intellicart/` | [work/intellicart/](automex/work/intellicart/case-study-concept.html) | Review the marketplace overview, shopper and seller workflows, and expandable project cover. Both brands use this reference. Compare the [six-image gallery preview](automex/work/intellicart/case-study-concept.html?gallery=six#gallery). |
| **Job Prep · Demo** | `/{locale}/work/job-prep/` | [Shared case study concept](automex/work/intellicart/case-study-concept.html) | Use the same layout for the practice interview, feedback workflow, and published project media. |
| **About** | `/{locale}/about/` | `about/` | Who the brand serves, what it does, and how clients work with it. [Approved shared reference](automex/about/about-concept.html). Both sites use their own artwork and published About copy. Infinity’s Dari and Pashto layouts mirror the desktop columns and cards. |
| **Contact & Request a Quote** | `/{locale}/contact/` | `contact/` | Contact details and inquiry form, including preselected service or capability where applicable. Ask for the project country on Automex and the Afghan province or city on Infinity. [Automex English concept](automex/contact/contact-concept.html). |
| **Privacy** | `/{locale}/privacy/` | `privacy/` | A readable privacy notice layout and a contact path for privacy questions. |
| **Page Not Found** | HTTP 404 | `errors/404/` | A short explanation and a way back to Home or Services. |
| **Server Error** | HTTP 500 | `errors/500/` | A short error message and a recovery action. |
| **Temporarily Unavailable** | HTTP 503 | `errors/503/` | A short localized message inside the site layout. Reuse the same typography and spacing as Page Not Found. |

Reuse the service-page layout for all six categories. Use Digital Marketing to establish the featured-video version and Cybersecurity to establish a version without featured media. Reuse the capability layout for other published capabilities. A capability with no approved demo still has its details and quote action.

Cybersecurity capability drafts include penetration testing, vulnerability assessment, security audits, compliance readiness, security monitoring, and incident response. Confirm the brand's offering before turning any draft into a specific page for design. Other capability pages follow the same workflow below.

Mobile menu, Infinity language switcher, quote validation, submission confirmation, video playback, and unavailable media are companion states. Save a requested state with its parent page. The Home references include the expanded mobile navigation and Infinity's expanded language control, with published alternatives and the current language indicated.

## Work directory mockup

Open the [Work directory concept](automex/work/work-directory-concept.html) in a local checkout with the brand kit. The default view is Automex English. Use `?view=infinity-prs`, `?view=infinity-ps` or `?view=infinity-en` for Infinity. The single HTML file shows the two published Home Featured Work cards in their locale’s reading order. Each published cover sits in front of two [supporting demo illustrations](automex/work/card-images/) prepared for the mockup. Covers and case study links use each brand’s public site and require a network connection. The Owner approved the layered card design on December 3.

## Services directory mockups

The [responsive directory concept](automex/services/services-directory-concept.html) was approved on December 3. Open the HTML in a local checkout with the brand kit. It defaults to Automex English. Append `?view=infinity-prs`, `?view=infinity-ps` or `?view=infinity-en` to review Infinity. The prototype uses the published directory copy, each brand’s service artwork and the two public service videos available on December 3.

The original directory uses the published Services introduction, Home service cards in published order, the standard site header and footer, and the localized quote panel. The cards use the shared one-, two-, and three-column layout. The full-page PNGs show the mobile and desktop review states.

| Brand and language | Desktop at 1440 px | Mobile at 390 px |
|---|---|---|
| Automex · English | [Desktop](automex/services/01-services-directory.png) | [Mobile](automex/services/01-services-directory-mobile.png) |
| Infinity · Dari | [Desktop](infinity/services/01-services-directory.png) | [Mobile](infinity/services/01-services-directory-mobile.png) |
| Infinity · Pashto | [Desktop](infinity/services/01-services-directory-ps.png) | [Mobile](infinity/services/01-services-directory-mobile-ps.png) |
| Infinity · English | [Desktop](infinity/services/01-services-directory-en.png) | [Mobile](infinity/services/01-services-directory-mobile-en.png) |

## Service and capability layouts

Use the approved Services directory for the standard header, footer, accent dash, and gutters. Use the Home palette for fallback heroes. Infinity uses its Home artwork. This is the shared layout for service and capability pages. Automex English capabilities use the approved [capability detail design](#automex-capability-detail-prototype).

| Order | Service detail | Capability detail |
|---|---|---|
| Hero | Use the published title and goal. Use a full-width image with a text scrim, a full-width player with the title above its controls, or the brand's Home artwork on the fallback surface. | Use the same hero with the capability title, summary, and published hero media when available. |
| Overview | Set the published rich text in a readable column beneath the hero. | Show the capability description under the hero. |
| Main section | Use full capability sections in CMS order. Split image sections on wide screens, let video span its section, and stack everything on mobile. Give each section a detail action and include a direct gallery link when work is published. | Group approved media by example and preserve the published caption and description. Give single assets room to fill the gallery and stack mixed media on mobile. |
| Contact | Shared Home panel with a localized quote action that carries the service. | The same panel carries the service and capability. |

Use a back link to the published parent in each hero. Keep directional icons aligned to the reading direction. Render the fallback hero when eligible media is absent and omit empty galleries. Keep approved video captions, caption tracks, posters, and demo labels. Hide individual gallery image captions where the demo label already identifies the example.

Digital Marketing & SEO, Cybersecurity, SEO, and Video Marketing remain the representative routes in the [page inventory](#page-inventory). The layout also covers the other published services and capabilities through the same templates.

### Automex service detail prototype

Open the [Digital Marketing & SEO HTML prototype](automex/services/digital-marketing/service-detail-concept.html) directly from the repository. The centered filmstrip opens the campaign demo on demand. The overview and eight filterable capability sections reproduce a snapshot of Automex English Wagtail copy in published order. Each section exposes its full scope, demo, capability page and gallery. The detail and gallery links use the [running Automex preview](http://127.0.0.1:4341/en/services/digital-marketing/). The topic filters, non-media illustrations and local project brief are design proposals. The MP4 uses the existing local video originals folder.

[FE-05.5](../../plans/frontend/v1-development.md#fe-055--implement-the-automex-digital-marketing--seo-design) adapts this design to the [Automex Astro renderer](../../packages/ui/src/services/ServiceShowcase.astro). The published page uses the shared site navigation and footer, Wagtail copy and same-origin media. Its quote actions open Contact with the service and source path selected.

[FE-05.6](../../plans/frontend/v1-development.md#fe-056--improve-automex-marketing-video-loading-and-reuse-the-home-quote-section) uses the Home quote section and the shared footer with the compact marketing header. When a video has no published poster, the page uses the Automex [landscape](../../brand-kit/automex/assets/video-poster-landscape.webp) or [portrait](../../brand-kit/automex/assets/video-poster-portrait.webp) poster. The video is requested when a visitor opens its preview.

The [marketing capability card revision](../../plans/frontend/v1-development.md#fe-0510--restructure-automex-marketing-capability-cards) uses five desktop rows in CMS order. The heading leads directly into the first card. Consistent row gaps separate groups, and the compact pair moves side by side on tablets before stacking on phones. The second row stacks two compact cards beside a lead card. Each card links to its detail page and offers playback when the capability has a published video.

[FE-05.14](../../plans/frontend/v1-development.md#fe-0514--apply-the-digital-marketing-design-to-all-automex-services) uses this layout across all six Automex services. Each service has its own hero artwork, published capability cards and available work examples. The card rows adapt to the number of capabilities.

### Automex capability detail prototype

Open the [SEO capability HTML mockup](automex/services/digital-marketing/seo/capability-detail-concept.html) directly from the checkout. The English SEO example follows the service prototype’s inset navigation and centered, three-panel hero. The center opens the search illustration. A site diagram and local map flank it. The gallery pairs an illustrated review with a dark feature for the two automotive demos. [FE-05.7](../../plans/frontend/v1-development.md#fe-057--prototype-an-automex-capability-detail-page) covers the design review.

[FE-05.8](../../plans/frontend/v1-development.md#fe-058--implement-the-approved-automex-capability-layout) adapts the concept to the [Automex capability renderer](../../packages/ui/src/services/CapabilityPage.astro). It uses Wagtail’s published title, scope and gallery groups, with the Home quote panel and shared footer. Published video posters take priority. Fallbacks follow the published dimensions when available. When hero media is absent, the service’s image fills the three-panel layout and published demos stay in the gallery. The six [Automex service images](../../apps/automex/src/assets/service-heroes/) also provide fallback artwork on the main service pages.

The [SEO gallery revision](../../plans/frontend/v1-development.md#fe-0512--separate-seo-images-and-videos) provides the light image gallery and navy video section for [all Automex English capability pages](../../plans/frontend/v1-development.md#fe-0513--use-the-seo-gallery-on-all-automex-capabilities). Both use the existing media viewer.

### Infinity service and capability detail pages

Infinity uses the service and capability layouts above with its ice and blue palette, published media, and [service fallback artwork](../../apps/infinity/src/assets/service-heroes/). Dari and Pashto mirror the card and gallery columns and use Noto Naskh Arabic. English reads left to right. [FE-05.15](../../plans/frontend/v1-development.md#fe-0515--apply-the-detail-page-designs-to-infinity)

## How to save mockups

1. Create or reuse the page folder under `designs/public-website/automex/` or `designs/public-website/infinity/`. Follow the inventory paths for nested service, capability, and case study pages.
2. Save each section as its own PNG. Put the shared header and the page's hero in a single image. Continue with numbered, descriptive filenames in page order. For Home, use `01-hero-and-header.png`, `02-services-section.png`, `03-quote-section.png`, and `04-footer.png`. If an approved Work section is added later, record its filename and place in the page order here.
3. Add `-mobile` before `.png` for mobile views. The desktop image uses the base name. Infinity's base design is Dari. Append `-ps` or `-en` for additional Infinity locale views, such as `01-hero-and-header-mobile-ps.png`.
4. Save standalone artwork with the section it belongs to, using a descriptive filename such as `hero-artwork.png`. Keep companion states in the page folder with names such as `menu-open-mobile.png`, `quote-validation.png`, or `quote-confirmation.png`.
5. Open the exported images before marking them ready for review. Check contrast, text wrapping, touch targets, and clipping. For RTL mockups, check reading order, directional icons, and any text mixed with phone numbers or email. Label illustrative media and use real client names, metrics, and claims only when verified for publication.

## Add a feature page before designing it

If a requested feature needs a new public page, add a row to **Page inventory** in this file first. Record the brand or brands, page title, route, design folder, purpose, and the main action or states to show. For a new capability or case study, add the specific page and slug even if it uses an existing template. Create its folder and mockups after that entry is in place, then link the saved review files here. For a new state within an existing page, record it under that page or in the companion states before designing it.

## Home showcase layout

The [Home revision](../../plans/frontend/v1-development.md#fe-048--apply-the-service-showcase-design-to-both-home-pages) uses the detail-page compact header and three-panel hero on both brands. The six services use one wide card, a lead with two stacked compact cards, another wide card, and a final wide card. The layout follows the published order, mirrors in Dari and Pashto, and stacks on phones. The hero links directly to these cards, with the directory link below them.

## Current Home assets

| Brand | Desktop | Mobile | Artwork |
|---|---|---|---|
| Automex | [Hero and header](automex/home/01-hero-and-header.png) | [Hero and header](automex/home/01-hero-and-header-mobile.png) | [Original artwork](automex/home/hero-artwork.png) |
| Infinity · Dari | [Hero and header](infinity/home/01-hero-and-header.png) | [Hero and header](infinity/home/01-hero-and-header-mobile.png) | [Original artwork](infinity/home/hero-artwork.png) |

### Services section

The Home Services section shows published service categories and a link to the full directory. Each card links to its localized service page. On Infinity’s Dari and Pashto layouts, the grid starts at the right and the link arrows point left.

| Brand | Desktop | Mobile |
|---|---|---|
| Automex | [Services section](automex/home/02-services-section.png) | [Services section](automex/home/02-services-section-mobile.png) |
| Infinity · Dari | [Services section](infinity/home/02-services-section.png) | [Services section](infinity/home/02-services-section-mobile.png) |

Featured Work reuses the Home section heading, action, and card styles. It appears between Services and the quote section when the active brand and locale has published case studies. Cards use the published cover, title, and summary. Infinity's Pashto and English Home layouts adapt the same section references using the locale's reading direction and typography.

### Quote section and footer

The Home quote section sends visitors to the Contact page in their current language. The shared footer examples show the home logo link, Services, About, Contact, and Privacy. Use the published navigation links for the active brand and language when implementing the footer. The mockup copy and link set are for design review.

| Brand and language | Quote desktop | Quote mobile | Footer desktop | Footer mobile |
|---|---|---|---|---|
| Automex · English | [Quote](automex/home/03-quote-section.png) | [Quote](automex/home/03-quote-section-mobile.png) | [Footer](automex/home/04-footer.png) | [Footer](automex/home/04-footer-mobile.png) |
| Infinity · Dari | [Quote](infinity/home/03-quote-section.png) | [Quote](infinity/home/03-quote-section-mobile.png) | [Footer](infinity/home/04-footer.png) | [Footer](infinity/home/04-footer-mobile.png) |
| Infinity · Pashto | [Quote](infinity/home/03-quote-section-ps.png) | [Quote](infinity/home/03-quote-section-mobile-ps.png) | [Footer](infinity/home/04-footer-ps.png) | [Footer](infinity/home/04-footer-mobile-ps.png) |
| Infinity · English | [Quote](infinity/home/03-quote-section-en.png) | [Quote](infinity/home/03-quote-section-mobile-en.png) | [Footer](infinity/home/04-footer-en.png) | [Footer](infinity/home/04-footer-mobile-en.png) |

### Mobile menu and Infinity language switcher

The mobile menu expands below the header, highlights the current page, and includes the localized quote action. Infinity's language switcher opens below its own trigger. It shows language names in their own scripts and marks the current language with a check. Opening either control closes the other. Escape closes the open control and returns focus to its trigger.

Use the exact published alternate paths for the page being viewed. Omit unavailable languages and hide the switcher when the page has no published alternatives. Home labels and hero copy in these examples are for design review.

| Brand and language | Mobile menu | Language switcher desktop | Language switcher mobile |
|---|---|---|---|
| Automex · English | [Menu](automex/home/menu-open-mobile.png) | — | — |
| Infinity · Dari | [Menu](infinity/home/menu-open-mobile.png) | [Switcher](infinity/home/language-switcher-open.png) | [Switcher](infinity/home/language-switcher-open-mobile.png) |
| Infinity · Pashto | [Menu](infinity/home/menu-open-mobile-ps.png) | [Switcher](infinity/home/language-switcher-open-ps.png) | [Switcher](infinity/home/language-switcher-open-mobile-ps.png) |
| Infinity · English | [Menu](infinity/home/menu-open-mobile-en.png) | [Switcher](infinity/home/language-switcher-open-en.png) | [Switcher](infinity/home/language-switcher-open-mobile-en.png) |

Continue with another section or page when requested. Link its review images here or in its inventory entry.
