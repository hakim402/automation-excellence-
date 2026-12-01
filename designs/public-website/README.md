# Automex and Infinity public website designs

Use this guide to plan, create, and save public website mockups for both brands. The [website requirements](../../requirements/WEBSITE-REQUIREMENTS.md) define the features. The [project structure](../../tech-stack/PROJECT-STRUCTURE.md) defines the public routes.

## Brand and layout direction

| Site | Design direction | Language |
|---|---|---|
| **Automex** · `automex.tech` | Use the angular artwork, bold type, and generous spacing from the current Home hero. Use navy `#0B2545` for strong surfaces and red `#C9341A` for the primary quote action. Use Space Grotesk for headings and Inter for body and controls. [Automex brand kit](../../brand-kit/automex/BRAND-GUIDELINES.md) | English, left to right. Write for international clients. |
| **Infinity** · `infinity-solutions.pro` | Use the light, open composition and glass-loop artwork from the current Home hero. Use deep blue `#243672` for headings, action blue `#1E5FA8` for buttons and links, and cyan `#3FBAEB` for accents. Use Noto Naskh Arabic for Dari and Pashto, and Space Grotesk and Inter for English. [Infinity brand kit](../../brand-kit/infinity/BRAND-GUIDELINES.md) | Design in Dari first. Review Pashto right-to-left and English left-to-right where navigation, text wrapping, media, or forms can change. Write for clients in Afghanistan. |

Open the latest Home mockup for the relevant brand before designing its next screen. Carry its header, typography, spacing, and primary action through to other pages. Start sections with their headings and omit eyebrow labels in every brand and locale. Use the supplied logo variant for the background and keep the logo artwork upright in RTL. Use the [CSS Modules and design token guide](../../brand-kit/CSS-MODULES.md) for color roles, type, and component styling.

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
| **About** | `/{locale}/about/` | `about/` | Who the brand serves, what it does, and how clients work with it. |
| **Contact & Request a Quote** | `/{locale}/contact/` | `contact/` | Contact details and inquiry form, including preselected service or capability where applicable. Ask for the project country on Automex and the Afghan province or city on Infinity. |
| **Privacy** | `/{locale}/privacy/` | `privacy/` | A readable privacy notice layout and a contact path for privacy questions. |
| **Page Not Found** | HTTP 404 | `errors/404/` | A short explanation and a way back to Home or Services. |
| **Server Error** | HTTP 500 | `errors/500/` | A short error message and a recovery action. |
| **Temporarily Unavailable** | HTTP 503 | `errors/503/` | A short localized message inside the site layout. Reuse the same typography and spacing as Page Not Found. |

Reuse the service-page layout for all six categories. Use Digital Marketing to establish the featured-video version and Cybersecurity to establish a version without featured media. Reuse the capability layout for other published capabilities. A capability with no approved demo still has its details and quote action.

Cybersecurity capability drafts include penetration testing, vulnerability assessment, security audits, compliance readiness, security monitoring, and incident response. Confirm the brand's offering before turning any draft into a specific page for design. Other capability pages follow the same workflow below.

Mobile menu, Infinity language switcher, quote validation, submission confirmation, video playback, and unavailable media are companion states. Save a requested state with its parent page. The Home references include the expanded mobile navigation and Infinity's expanded language control, with published alternatives and the current language indicated.

## How to save mockups

1. Create or reuse the page folder under `designs/public-website/automex/` or `designs/public-website/infinity/`. Follow the inventory paths for nested service, capability, and case study pages.
2. Save each section as its own PNG. Put the shared header and the page's hero in a single image. Continue with numbered, descriptive filenames in page order. For Home, use `01-hero-and-header.png`, `02-services-section.png`, `03-quote-section.png`, and `04-footer.png`. If an approved Work section is added later, record its filename and place in the page order here.
3. Add `-mobile` before `.png` for mobile views. The desktop image uses the base name. Infinity's base design is Dari. Append `-ps` or `-en` for additional Infinity locale views, such as `01-hero-and-header-mobile-ps.png`.
4. Save standalone artwork with the section it belongs to, using a descriptive filename such as `hero-artwork.png`. Keep companion states in the page folder with names such as `menu-open-mobile.png`, `quote-validation.png`, or `quote-confirmation.png`.
5. Open the exported images before marking them ready for review. Check contrast, text wrapping, touch targets, and clipping. For RTL mockups, check reading order, directional icons, and any text mixed with phone numbers or email. Label illustrative media and use real client names, metrics, and claims only when verified for publication.

## Add a feature page before designing it

If a requested feature needs a new public page, add a row to **Page inventory** in this file first. Record the brand or brands, page title, route, design folder, purpose, and the main action or states to show. For a new capability or case study, add the specific page and slug even if it uses an existing template. Create its folder and mockups after that entry is in place, then link the saved review files here. For a new state within an existing page, record it under that page or in the companion states before designing it.

## Current Home assets

| Brand | Desktop | Mobile | Artwork |
|---|---|---|---|
| Automex | [Hero and header](automex/home/01-hero-and-header.png) | [Hero and header](automex/home/01-hero-and-header-mobile.png) | [Original artwork](automex/home/hero-artwork.png) |
| Infinity · Dari | [Hero and header](infinity/home/01-hero-and-header.png) | [Hero and header](infinity/home/01-hero-and-header-mobile.png) | [Original artwork](infinity/home/hero-artwork.png) |

### Services section

The Home Services section shows the six service categories and a link to the full directory. Use three columns on desktop and a single stack on mobile. Each card links to its localized service page. On Infinity’s Dari layout, the grid starts at the right and the link arrows point left.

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
