# Automex and Infinity Website System Requirements v1

Status: Draft for review

## 1. Purpose and markets

The websites shall help visitors understand what each company offers, see examples of its work, and request a quote or consultation. Automex shall serve international clients in English. Infinity shall serve clients in Afghanistan and offer Dari, Pashto, and English, with Dari as the default. Infinity's Dari and Pashto pages, forms, and messages shall support right-to-left reading.

Each brand shall have its own Home, Services, Work, About, Contact and Request a Quote, and Privacy pages. Automex shall have an independently deployable frontend at `automex.tech`, and Infinity shall have an independently deployable frontend at `infinity-solutions.pro`. The two websites shall share one backend and one admin panel. Each brand shall control which services, capabilities, work examples, and translations it publishes.

Pages and forms shall be usable on mobile and desktop and support keyboard navigation. Each site's sitemap shall include its own published pages and languages. The Work directory and its navigation entry shall appear for a brand and language when it has at least one approved, live case study and shall disappear when the last one is unpublished.

**HOME-01.** Automex English and Infinity Dari, Pashto, and English shall use the detail-page compact header and centered three-panel hero on Home. Home shall use each brand’s published hero media or its own fallback artwork. The Home Services section shall show published services in editorial order with the same cards as the capability catalog. With six services, desktop shows one wide card, a lead beside two stacked compact cards, another wide card, and a final wide card. Cards stack in reading order on phones. Each card opens its service page and offers on-demand playback when a published service video is available.

## 2. Dynamic service pages

**SVC-01.** The Services directory shall link to one main page for each of the six service categories published for the current brand. A service page shall explain the main goal of the service, the problems it addresses, and what clients can request. Its content, capability list, featured media, and publication status shall be editable in the admin.

The Automex English and Infinity Dari, Pashto and English directories shall use the compact header, a linked service-image hero, and a responsive catalog in publication order. Each card shall show the current brand’s service artwork and details link, with an on-demand video action when published. Reuse the localized Home quote panel and site footer. Mirror directional layout and links in Dari and Pashto.

**SVC-02.** On Automex English and Infinity Dari, Pashto, and English, each main service page shall show its published capabilities in editorial order after the service overview. The standard service detail layout shall include the published title, summary, full description, optional approved image or video, and a link to the dedicated capability page. The dedicated page shall support a full-width image or video and all approved demo groups, with captions and descriptions.

All service detail pages for Automex English and Infinity Dari, Pashto, and English shall use the Digital Marketing & SEO design, with the compact header, centered three-panel hero, overview, capability catalog, available work examples, Home quote section, and shared footer. The capability heading shall lead directly into all published cards in editorial order. For eight capabilities the desktop rows shall contain one feature, a lead card beside two stacked compact cards, one feature, two smaller cards and a final wide card. Each card shall show a static image or illustration and offer Read more, with Play video when an approved capability video exists. The detail page shall provide the full scope and gallery. The page shall link to the existing Contact page with the service selected.

On Automex English and Infinity Dari, Pashto, and English, published capability pages shall use the approved centered hero and grouped gallery layout. The page shall link back to its parent service and offer direct navigation to the overview and work examples when present. On every capability page across all six service families, published work shall appear in an Image gallery followed by Videos. Show each section only when it has media, preserving editorial order and demo context within each section.

**SVC-03.** Each service page shall support a full-width hero with an approved image or playable video. An existing approved featured video can supply the hero when no dedicated media is available. When neither is available, the frontend shall render a branded fallback hero. Video Marketing shall support its own hero and demo videos. Editors may use the same approved video in multiple placements or choose different media for each.

Both brands’ service and capability pages shall use an image for the relevant service and brand when published hero media is unavailable. A published featured video remains eligible on a main service page. Capability demos stay in the work gallery.

Both brands’ service and capability detail pages shall use orientation-appropriate poster artwork for published videos without their own poster. Display the poster without downloading the video on page load, and start the selected video when the visitor opens its preview.

**SVC-04.** A capability entry with published demo media shall offer a link to view the work on its detail page. A published capability with no approved demo shall still explain the offering and let visitors send an inquiry. Its demo section shall stay hidden until approved media is available. The service and capability pages shall both offer a quote or consultation action that carries the current selection into the form. Both brands’ capability pages shall reuse the Home quote section and shared site footer.

| Service page | Main goal | Capability examples for review |
|---|---|---|
| Website & Web Services | Help businesses improve their online presence and serve customers through the web. | Business websites and redesigns, landing pages, e-commerce, customer portals, website optimization, and maintenance. |
| Software Development | Help businesses manage operations and connect their tools through custom software. | CRM, inventory and order management, dashboards, internal tools, API integrations, and cloud solutions. |
| Mobile App Development | Help customers and teams complete their work on mobile devices. | iOS, Android, cross-platform apps, employee and field-service apps, logistics apps, and real estate apps. |
| AI & Automation | Reduce repetitive work and improve how businesses respond to customers and leads. | AI agents, chatbots, lead qualification, booking, follow-up, CRM automation, and workflow integrations. |
| Digital Marketing & SEO | Help businesses get discovered, reach customers, and measure their marketing results. | SEO, content, paid advertising, social media, email marketing, branding, graphic design, video marketing, and reporting. |
| Cybersecurity | Help businesses understand and reduce security risk. | Draft capability pages for penetration testing, vulnerability assessment, security audits, compliance readiness, security monitoring, and incident response. Confirm availability and scope for each brand before publishing. |

## 3. Digital Marketing & SEO example flow

1. **Services → Digital Marketing & SEO.** The main page explains the service goal, includes the featured marketing video, and lists capabilities such as SEO and Video Marketing with short descriptions.
2. **Digital Marketing & SEO → SEO.** The SEO entry briefly explains the offer. Selecting its work link opens a dedicated SEO page with more detail and approved photos, screenshots, or videos of the work. Examples can include a website improvement or a redacted search performance report. Any public results must be verified.
3. **Digital Marketing & SEO → Video Marketing.** Selecting Video Marketing opens its own capability page. Visitors can play the demo video there and see supporting images when available. The featured marketing video remains playable directly on the main service page.
4. **Capability page → Request a Quote.** An inquiry started on the SEO page arrives with Digital Marketing & SEO and SEO already selected. The same flow applies to capabilities across all six services.

## 4. Shared admin and inquiry requirements

**ADM-01.** Staff shall be able to create, edit, preview, reorder, publish, and unpublish service content, capabilities, and related demos from one admin panel. Staff shall be able to edit a capability summary and description and choose the service hero, capability hero, capability media shown on the parent service, and the dedicated capability gallery. Media selections shall follow the existing brand, locale, and publication workflow.

**ADM-02.** Publication shall be controlled by brand and language. A capability or demo shall appear publicly only while it and its parent content are published for the current brand and language. Unpublished content shall stay out of listings and direct public links. The owner can manage both brands. Other staff shall access only the content and inquiries allowed by their assigned brands and duties.

**ADM-03.** Staff shall provide captions for work examples, alternative text for informative images, and captions for videos with speech. Client work requires publication permission, and demonstration material must be identified as a demo. Cybersecurity examples shall use approved, redacted materials such as a sample findings summary or remediation overview.

**ADM-04.** The admin shall manage company pages, case studies, and per-page search metadata. For each brand and language, staff shall be able to edit Home copy, calls to action, and approved media in the predefined Hero, Services, Featured Work, and Contact sections. The Services and Featured Work sections shall use published records. Brand-specific layouts and styles shall remain in the frontends.

Home pages for both brands shall display images without visible captions while retaining alternative text. Published case study titles shall retain their demo labels where applicable. The Work directory and Home Featured Work shall share responsive case study cards in their published order for Automex English and Infinity Dari, Pashto and English. IntelliCart and Job Prep shall pair their published covers with the first two distinct additional published gallery images, in gallery order. When fewer than two eligible gallery images are available, the rear panels shall use the approved pair of project illustrations. The Work directory shall show its published introduction and reuse the localized Home quote section and site footer. Dari and Pashto shall mirror the card layout and directional controls.

Case study details for Automex English and Infinity Dari, Pashto, and English shall use the approved responsive layout with the published title, project copy, available media, and related services. When one image is available, show a single preview that opens at full size. When several are available, show a selected image and thumbnails in editorial order, with previous and next controls on the gallery and in the enlarged view. Hide empty media sections, preserve video captions, and defer video loading until playback. Reuse the localized Home quote section and site footer. Mirror layout and directional controls in Dari and Pashto. Use underline-free case study links and controls with brand-colored hover states and clearly visible keyboard focus.

The About page shall use the approved responsive layout for Automex English and Infinity Dari, Pashto, and English. Show the published company introduction, project approach and post-launch support content with each brand’s own artwork, the localized Home quote section and the shared site footer. In Dari and Pashto, mirror the split layouts, card order and directional links.

Public layouts for both brands and all locales shall start sections with their main heading and omit eyebrow labels. The Home hero shall extend across the viewport below a translucent header, with a centered mobile layout. Infinity shall use Space Grotesk and Inter in English and Noto Naskh Arabic in Dari and Pashto.

**ADM-05.** For each brand, Settings shall expose the public site name, public email and phone, and approved logo. Staff shall be able to edit localized header and footer links and SEO defaults. Page metadata shall override those defaults. Navigation shall show only links to live pages for the active brand and language. Settings shall show configured domains and enabled and default languages as read-only values. Staff shall be able to manage their own Wagtail account. Only the Owner shall manage staff access and each brand's inquiry notification recipients.

**ADM-06.** The dashboard shall show current New inquiries, the unassigned subset, drafts, missing translations, and live pages. A missing translation is an enabled locale for which a page live in that brand's default language has no live counterpart. Count live pages per locale. The inquiry charts shall count saved inquiries by creation date across the last four completed weeks, with the preceding four weeks available for comparison in the trend chart. Recent inquiries, publishing activity, and items needing attention shall follow the same brand and role permissions as their source records. Staff shall be able to select only brands they can access.

**ADM-07.** Assign staff roles per brand. The Owner has access to both brands. Additional roles may be combined within an assigned brand.

| Role | Access |
|---|---|
| Owner | All content, publishing, inquiry, and settings actions. Manages accounts, brand assignments, notification recipients, and permanent deletion. |
| Editor | Creates, edits, saves drafts, and previews content and public settings. Uses media for the assigned brand. |
| Publisher | Has Editor access and can publish directly or unpublish content and public settings for the assigned brand. |
| Inquiry Manager | Reads, assigns, and updates inquiries and adds internal notes. Can retry failed notifications for the assigned brand. |

Enforce these permissions on direct links, API requests, media, and admin actions. Limit assignees and notification recipients to active staff with inquiry access for that brand. Record the actor and time for publication actions, permanent content deletion, staff access changes, and inquiry assignment, status changes, and deletion.

**ADM-08.** The shared admin shall offer Save draft, Publish, and Unpublish for pages, work demos, and public settings across both brands and all supported content languages. A Publisher or Owner can publish directly from the edit form. The current live revision stays public while a replacement is drafted. Unpublishing removes the affected page, its dependent public entries, and its placement-specific media links in that brand and language. Draft preview and revision history remain available, and an earlier revision can be restored as a draft.

**ADM-09.** The Owner shall be able to permanently delete website pages, service and capability pages, case studies, work demos, public settings records, and Media Library files for either brand. The admin shall confirm the record, brand, language when applicable, and any descendant pages that will be deleted. Deleting a page removes its same-language subtree, route aliases, and links to it without deleting separate translations or reusable assets. Deleting a work demo removes its placements. Deleting a Media Library file automatically removes its demo, poster, caption, and logo references in all languages of its brand. Clear unusable placements, return empty published demos to draft, and withhold spoken videos that lose their final caption track. Delete the original and any rendition from active private storage. Remove access through public and draft paths and retain a deletion audit with the actor, record identity, brand, and time.

**ADM-10.** Editors, Publishers, and Owners shall be able to rename Media Library assets within their authorized brands. Renaming updates the library title while preserving the file, rendition, placements, and placement-specific captions and alternative text.

**INQ-01.** A quote request shall collect the visitor's name, email, and project description, with optional company name and phone number. Automex shall ask for the project country. Infinity shall ask for the Afghan province or city where the service is needed. The saved inquiry shall record the originating brand, language, page, and any selected service and capability.

**INQ-02.** The admin inbox shall support brand and service filters, assignment, internal notes, and the statuses New, In Progress, and Closed. The system shall save the inquiry before attempting to notify the assigned brand's staff. Visitors shall receive on-screen confirmation after submission. The form shall provide localized validation messages and spam protection.

**INQ-03.** An identical retry of a submitted form within 24 hours shall return the original confirmation and create a single inbox record and notification job. The same submission ID with changed details shall require a new submission ID. An inquiry shall remain visible if staff email fails. After the scheduled attempts are exhausted, the inbox shall show the failed delivery, and the Owner shall receive an operations alert through a channel independent of inquiry email. An Inquiry Manager or Owner may retry that delivery.

**INQ-04.** Keep closed inquiries for 12 months after their latest closure. Flag open inquiries after 12 months without staff activity for Owner review. Allow the Owner to delete an inquiry earlier. Deletion shall remove its contact data, description, notes, and linked delivery and retry data from active storage. Keep only minimal audit information for deletions. Explain inquiry use and retention on each brand's localized Privacy page.

## 5. API and launch requirements

**API-01.** Both frontends shall use the same versioned internal API contract for content, media, previews, and inquiries. Each request shall be scoped to the calling frontend's brand and the requested locale. The contract shall define response fields, optional values, error codes, and quote preselection. Releases shall remain compatible with both deployed frontends. See the [implementation guide](../tech-stack/IMPLEMENTATION-GUIDE.md#3-define-the-versioned-api-contract).

**API-02.** When a published URL changes, the old path shall redirect permanently to the current live path within the same brand and locale. Unpublished targets shall return a localized 404. The sitemap, navigation, and canonical tags shall use current URLs.

**OPS-01.** Before launch, verify independent deployments and rollback for both frontends and the shared backend in staging. Restore an encrypted database and media backup together in an isolated environment and verify both sites. Monitor each public domain, the shared backend, the inquiry queue, and backup freshness. Assign a primary and backup operations contact and verify they receive alerts.

## 6. Acceptance criteria for v1

- A frontend release for either domain can be deployed independently. Both websites use the same backend, and staff manage both through the shared admin.
- Verify the linked Work and Home case study cards, layered imagery, Work quote and footer, and keyboard navigation in all four locales at desktop and phone widths.
- Verify case study details at desktop and phone widths in all four brand and locale combinations. Check no media, one image, several images, video captions, keyboard navigation and focus return, and RTL controls.
- Home uses the compact header, three-panel hero and six-service catalog. Verify phone and desktop layouts in all four brand and locale combinations, including RTL navigation for Infinity Dari and Pashto.
- Verify the directory’s linked hero, six-card composition, brand artwork, keyboard media controls and Home quote and footer at phone and desktop widths in all four brand and locale combinations.
- Publishing an eligible service displays its main page and directory entry for the selected brand. Its published capability entries open their own detail pages.
- The marketing main page plays an approved featured video. Its SEO work link opens a separate page that can show photos and videos, and its Video Marketing link opens a page with a playable demo.
- Every service detail page shows all of its published capabilities in editorial order without a topic filter. Card actions work by keyboard, and closing an approved media preview returns focus to its trigger.
- Both brands’ service detail pages display landscape and portrait video posters before playback, request the selected video on interaction, and reuse the Home quote section and shared footer.
- Both brands’ capability pages show the approved responsive design, preserve published gallery order and captions, and defer video requests until playback. On every capability page, images and videos open from their respective sections. The Home quote action carries the service and capability into Contact.
- Each brand and service family has a matching fallback hero. Infinity detail pages use RTL layout and localized controls in Dari and Pashto and LTR layout in English. A capability with work examples and no published hero uses its service image above the gallery.
- Staff can add or reorder a capability or replace a featured video in the admin, and the change appears on the intended public page after publication.
- Unpublishing a capability for Infinity removes its public entry and detail page there. A separately published Automex version stays available.
- A quote started on a Pashto Infinity capability page displays in the Infinity inbox with the correct language, service, and capability. The form and its messages read right to left.
- A published capability without approved demo media remains readable and accepts inquiries. Its page shows no empty media section.
- A localized Home or navigation edit stays in draft until a Publisher or Owner publishes it directly. A scoped Editor cannot publish or read inquiries without an additional role. Dashboard counts and lists reflect the selected brand and the signed-in user's permissions.
- An Owner can permanently delete a service and its same-language capabilities, a work demo, and a media file in use. Confirm that the deleted routes, previews, placements, and files are removed while separate translations and the other brand remain accessible.
- A renamed live URL redirects to its current path. When the target is unpublished, the old URL returns 404. A temporary backend outage returns a localized service error.
- Retrying the same quote creates one inquiry and one notification job. Simulated delivery failures reach the Owner after the retry limit. Expired closed inquiries are removed from active storage.
- Staging checks include an independent frontend rollback, a compatible backend rollback, and a database and media restore that preserves brand isolation and prior inquiry deletions.

## 7. Items to confirm before publication

- Confirm the capabilities each brand will offer, including the Cybersecurity catalog.
- Identify the main Digital Marketing & SEO featured video and the approved demos for SEO and Video Marketing. Confirm which content can be reused across brands.
- Confirm public contact details and which client work and results each brand may publish.
- Confirm the shared admin hostname, brand notification recipients, operations contacts, and the inquiry retention wording before launch.
