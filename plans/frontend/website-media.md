# Website media for editorial review

## Automex Digital Marketing capability assets

**Step FE-MEDIA-06. Status** Local organization verified. See the [verification record](../../progress/frontend/website-media.md#2026-12-02--fe-media-06--automex-marketing-exports-organized). **Scope** Automex English. **Requirements** [SVC-02–SVC-04](../../requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages). **Layout** [FE-05.8](v1-development.md#fe-058--implement-the-approved-automex-capability-layout).

Review the supplied Google Flow exports. Keep the featured reel and its poster under `service/`. Group the selected assets by capability, with a preview image where supplied and one deliverable illustration and walkthrough per capability. Use short filenames that describe the subject or placement. Move unused exports to a local archive outside the active set. Keep MP4s out of Git.

Verify media readability, capability coverage, source hashes after moving, ignored paths, and the exact assets staged for Git. Wagtail placement and publication are separate editorial steps.

## Automex marketing and website media drafts

**Step FE-MEDIA-07. Status** Drafts saved and verified on the VPS. **Scope** Automex English Digital Marketing & SEO and Website & Web Services. **Requirements** [SVC-02–SVC-04 and ADM-02–ADM-03](../../requirements/WEBSITE-REQUIREMENTS.md). **Layout** [FE-05.8](v1-development.md#fe-058--implement-the-approved-automex-capability-layout). [Verification record](../../progress/frontend/website-media.md#2026-12-02--fe-media-07--automex-marketing-and-website-media-drafts-verified)

Upload the selected local media through the Wagtail media service, using short searchable titles with spaces. Create demo drafts with alt text, captions, and matching posters. Link each service reel to its service hero and featured video, and link each capability’s own preview, hero, and detail gallery. Retain the current live revisions and keep local originals out of Git. Add English WebVTT for the reporting clip’s narration.

Verify hosted original hashes, draft previews and delivery, placement and locale boundaries, and the live revision IDs after saving.

**Step FE-MEDIA-08. Status** Published and verified. Publish the verified Automex English Work Demo revisions and their 16 service and capability revisions from FE-MEDIA-07 through the existing Wagtail workflow. Check exact revision IDs, approved demo media, both service reels, and every capability gallery. Verify public delivery and preserve unrelated content and language scopes. [Live verification](../../progress/frontend/website-media.md#2026-12-02--fe-media-08--automex-marketing-and-web-media-published)

## Infinity marketing and website media drafts

**Step FE-MEDIA-09. Status** Drafts saved and verified on the VPS. **Scope** Infinity English, Dari, and Pashto Digital Marketing & SEO and Website & Web Services. **Requirements** [SVC-02–SVC-04, ADM-02–ADM-03](../../requirements/WEBSITE-REQUIREMENTS.md). Use the FE-MEDIA-07 originals and placement pattern. [Verification record](../../progress/frontend/website-media.md#2026-12-02--fe-media-09--infinity-marketing-and-website-media-drafts-verified)

Copy the selected Automex originals into Infinity’s brand library once. Reuse them across locales and save scoped Work Demo and page drafts with localized captions and alternatives. Add Dari and Pashto subtitle tracks for the reporting clip and retain the original English track. Select the two service reels and the capability heroes, parent previews and galleries. Keep the current SEO illustration after the new demo and preserve live revisions.

Verify file hashes, page and brand boundaries, all 48 draft previews, and delivery of images, posters, videos, and caption tracks through the private preview API.

**Step FE-MEDIA-10. Status** Published and verified. Publish the 69 Infinity Work Demos from FE-MEDIA-09, then their 48 service and capability revisions in English, Dari, and Pashto. Verify the exact records, localized galleries, and public delivery for all three languages. [Live verification](../../progress/frontend/website-media.md#2026-12-02--fe-media-10--infinity-marketing-and-web-media-published)

## 1. FE-MEDIA-01 — Prepare and upload the images

**Status** Complete for image preparation and Wagtail upload. **Scope** Automex English and Infinity English, Dari, and Pashto. **Requirements** [SVC-02–SVC-04 and ADM-03](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Public page inventory](../../designs/public-website/README.md), [media delivery contract](../../packages/api-contract/FRONTEND-INTEGRATION.md#5-deliver-images-video-posters-and-captions), [frontend v1 plan](v1-development.md), [verification record](../../progress/frontend/website-media.md).

Prepare seven case study covers, one SEO illustration, and one poster for the future marketing reel. Save the source images under `assets/website-media/`. Use the same text-free images across languages. Upload each image to both brand libraries and title it with the subject, placement, asset type, and brand. The case study and SEO images are illustrations. The marketing poster is a concept image for editorial review until the reel is available.

| Source file under `assets/website-media/` | Subject for the illustration |
|---|---|
| `case-studies/car-flow/car-flow-cover.webp` | Dealership vehicles with restrained stock and sales motifs |
| `case-studies/jahez-warehouse-system/jahez-warehouse-system-cover.webp` | Carton receiving station with stock-tracking motifs |
| `case-studies/bazar-tejarat-rezayi/bazar-tejarat-rezayi-cover.webp` | An Afghan multi-vendor marketplace with varied goods and storefront motifs |
| `case-studies/jahez-shipping/jahez-shipping-cover.webp` | Shared-container shipping with route and status motifs |
| `case-studies/jahez-trade-co/jahez-trade-co-cover.webp` | Product sourcing and supplier coordination with product samples |
| `case-studies/intellicart/intellicart-cover.webp` | A demonstration marketplace with shopper and seller views |
| `case-studies/job-prep/job-prep-cover.webp` | Mock interview preparation with a microphone and feedback motifs |
| `services/digital-marketing/seo-work-example.webp` | A conceptual search visibility review with generic page and search elements |
| `services/digital-marketing/marketing-reel-poster.webp` | A marketing production scene with a camera, editing display, and campaign frames |

**Acceptance checks**

- Open every saved WebP and check its subject, legibility at card size, crop, and absence of client logos, readable mock data, and performance claims.
- Verify exactly one searchable upload per asset in each Wagtail brand library. Use image titles that identify the asset as an illustration or poster.
- Keep uploads available for editorial review. Page placements and publication follow approval. Frontend work starts after the website content and media are ready.

Search either brand library for `Case Study Cover Illustration` to find the seven covers. For the SEO image, search `SEO Work Example Illustration`. For the video still, search `Marketing Reel Concept Poster`. Each asset title ends with its brand name.

## 2. ImageGen prompts

The built-in ImageGen tool produced every image. Each subject prompt below used the same composition and visual constraints.

Use case: stylized-concept. A text-free editorial website image for Automex and Infinity, composed for a wide 16:9 card with the important elements in the middle 75% so it also crops well. Refined physical materials and high-end editorial lighting, navy and clear blues with warm neutral accents, distinct silhouette at thumbnail size. Original conceptual imagery. No legible text, no numbers, no branding, no logos, no watermarks, no reproduced client interface, and no indication of measured results.

### car flow cover

Create a dealership software case study cover. In a bright modern dealership with pale concrete and cool glass, a graphite compact SUV is in front of a softer second vehicle. Integrate a few understated floating inventory tiles, a vehicle silhouette, and sequential stock indicators. Car is the clear hero. No license plates, car badges or recognizable model details.

### jahez warehouse system cover

Create a warehouse receiving software case study cover. Eye-level at a modern goods-in desk, three brown cartons in different sizes, handheld barcode scanner, inventory shelf rows and subtle graphic stock marks. The foreground is a high quality product photograph with a faint blue data motif integrated behind the boxes. No people necessary, no readable label, no real barcodes.

### bazar tejarat rezayi cover

Create a case study cover for an Afghan multi-vendor marketplace. A refined editorial set displays a rolled textile with subtle Afghan-inspired geometric weaving, a ceramic bowl and modern boxed retail goods alongside layered storefront tiles with image-only product thumbnails. Bright warm daylight and subtle cobalt framing. Emphasize a varied marketplace rather than a single brand, and avoid cultural caricature.

### jahez shipping cover

Create a shipping software case study cover with a high oblique editorial view of a modern cargo terminal. A small group of slate and blue shipping containers forms a strong composition and a softly illuminated dotted route links abstract status markers between two points. Blue coastal light, one warm rust container, restrained overlay, no flags or readable container markings.

### jahez trade co cover

Create a product sourcing case study cover. A warm daylight top-down sourcing desk with neatly arranged material swatches, a small sample carton, a neutral product sample and three abstract decision cards showing check symbols. Subtle blue notebook and charcoal worktop accents. A distinct product procurement scene with tactile objects, no documents with writing.

### intellicart cover

Create a demonstration e-commerce project cover. Two balanced freestanding frosted-glass screens in a clean navy-to-cobalt studio, one uses image-only storefront product tiles, the other simple seller card shapes and a few parcels. A small realistic package and mint shopper accent give scale. Keep all interface details stylized and text-free, with no actual screenshots.

### job prep cover

Create a mock interview application demo cover. An editorial work desk in a dark-blue ambient studio with a compact unbranded microphone, open laptop with a faint abstract video call avatar and softly lit feedback shapes, no real person or transcript. Realistic materials, bright soft light from the left, uncluttered, microphone clearly visible.

### seo work example

Create a conceptual search visibility review illustration for an SEO services demo. A clean light studio with stacked browser frames, a magnifying glass, image-only preview boxes and a small set of solid audit check marks. Show reviewing page structure and search presence. Avoid graphs implying gains, ranking positions, search engine logos, screenshots, and any real or fabricated metrics.

### marketing reel poster

Create a concept poster for a future digital marketing reel. Cinematic close-up of an unbranded cinema camera on a small production rig with two out-of-focus editing frames in a deep navy studio. Blue edge light, a subtle warm key, subject centered for the video player overlay. No play button, headline, title, or claim that this is an actual frame from a video.

## 3. FE-MEDIA-02 — Attach covers, the SEO example, and Home artwork

**Status** Complete for draft placement. **Scope** Automex English and Infinity English, Dari, and Pashto. **Requirements** [SVC-02, SVC-04, ADM-01–ADM-04](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-MEDIA-01 and the Home, SEO, and case study drafts. **Verification** [Placement audit](../../progress/frontend/website-media.md#2026-12-01--fe-media-02--draft-media-placements-verified).

Upload the existing [Automex](../../designs/public-website/automex/home/hero-artwork.png) and [Infinity](../../designs/public-website/infinity/home/hero-artwork.png) hero artwork to their respective Wagtail libraries. Create one Work Demo draft per image placement in each brand and language. Write captions in the page language and provide alternative text for informative images. Attach the seven covers to the case study cover slots, the SEO illustration to the SEO capability, and the hero artwork to Home. The marketing reel and its poster placement follow reel delivery.

**Acceptance checks**

- Each brand library contains one copy of its hero artwork. Cover and SEO references point to the correct brand library images.
- Verify 28 case study covers, four SEO demo placements, and four Home hero placements. Each placement resolves to a Work Demo draft in the same brand and language.
- Keep all 36 page updates and Work Demo records as drafts for review.

## 4. FE-MEDIA-03 — Attach the uploaded video production samples

**Status** Complete for draft placement. **Scope** Automex English and Infinity English, Dari, and Pashto. **Requirements** [SVC-02–SVC-04 and ADM-03](../../requirements/WEBSITE-REQUIREMENTS.md). **References** [Media contract](../../packages/api-contract/FRONTEND-INTEGRATION.md#5-deliver-images-video-posters-and-captions), [backend media picker plan](../backend/v1-development.md), and [verification record](../../progress/frontend/website-media.md#2026-12-02--fe-media-03--video-draft-placements-verified).

Identify the two already uploaded MP4 files by their SHA-256 hashes. Make both available in each brand library. Use the landscape clip first in the Work Demo assigned to the Featured video slot on all service pages. Add both clips to capability and case study galleries with an explicit video production sample caption. Preserve the existing hero art, covers, and SEO illustration. Save new revisions as drafts. The original audio needs review before publication because speech and caption requirements are unresolved.

**Acceptance checks**

- Verify 24 service drafts, 156 capability drafts, and 28 case study drafts against the scoped Work Demos. Check that prior live revisions and other media placements are retained.
- Check both Astro applications, the backend, and MP4 decoding. Record any frontend rendering and publication gaps.

## 5. FE-MEDIA-04 — Upload the remaining local videos

**Status** Complete. **Scope** Automex and Infinity Media Libraries. **Requirements** [ADM-01 and ADM-02](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-MEDIA-03 and the source files under `assets/website-video/`. **Verification** [Library import record](../../progress/frontend/website-media.md#2026-12-02--fe-media-04--local-video-library-import-verified).

Compare each local MP4 with the media already uploaded to each brand by SHA-256. Upload missing videos using searchable titles that include their orientation and sequence. Add the local source directory to Git’s ignore rules. The library import does not create page placements.

**Acceptance checks**

- Verify all six source files by hash in each brand library and count one match per brand and file.
- Confirm Git ignores every source file under the directory and that the change contains only the ignore rule and project records.

## 6. FE-MEDIA-05 — Review video audio and publish eligible page revisions

**Status** Complete for eligible revisions. **Scope** Automex English and Infinity English, Dari, and Pashto. **Requirements** [ADM-02, ADM-03, and ADM-08](../../requirements/WEBSITE-REQUIREMENTS.md). **Depends on** FE-MEDIA-03. **Verification** [Publication record](../../progress/frontend/website-media.md#2026-12-02--fe-media-05--eligible-page-revisions-published).

Check the two soundtracks locally. If they contain music and no speech, update the draft Work Demos to reflect that and publish them before publishing the dependent page revisions through the Wagtail review workflow. Leave client case studies without publication permission in draft.

**Acceptance checks**

- Verify each updated page and Work Demo has its latest revision live in the correct brand and language.
- Check representative live service, capability, and case study payloads and authenticated video delivery. Confirm case study drafts without publication permission remain out of public results.

## Software Development service images

**FE-MEDIA-11.** Create seven landscape stills for a fictional lighting workshop, one service cover and one image for each of the six published capabilities. Keep the source WebPs in the ignored local assets folder. Use separate brand libraries and localized Work Demos for Automex English and Infinity English, Dari and Pashto. Publish the service hero and each capability hero, service preview and gallery through the Wagtail workflow. Preserve existing galleries and featured videos. Verify exact revisions and image delivery on the public routes. Requirements SVC-01–04 and ADM-01–03.

**Status** Published and verified on 3 December 2026. [Publication checks](../../progress/frontend/website-media.md#software-development-images-published)

## Mobile App Development service images

**FE-MEDIA-12.** Prepare one service cover and seven capability images for a fictional property-services company. Store WebPs and prompts under local assets. Upload to each brand library, publish localized demos and their service hero, capability hero, service card and gallery placements in Automex English and Infinity English, Dari and Pashto. Verify live revisions, image delivery and browser rendering. [SVC-01–04 and ADM-01–03](../../requirements/WEBSITE-REQUIREMENTS.md).

**Status** Published and verified on 3 December 2026. [Public checks](../../progress/frontend/website-media.md#mobile-app-development-images-published)

## AI and Automation service images

**FE-MEDIA-13.** Create one service hero and six capability stills for a fictional bicycle shop. Save the WebPs and prompts locally under assets. Publish the seven images in each brand library and localize their Work Demos for Automex English and Infinity English, Dari and Pashto. Check the service heroes, capability heroes, service cards and gallery images against their live revisions and public delivery. [SVC-01–04 and ADM-01–03](../../requirements/WEBSITE-REQUIREMENTS.md).

**Status** Published and verified on 3 December 2026. [Public checks](../../progress/frontend/website-media.md#ai-and-automation-images-published)

## Cybersecurity service images

**FE-MEDIA-14.** Illustrate the existing live Cybersecurity service and six capability pages with fictional, redacted examples. Save WebPs and prompts in local assets. Use separate brand libraries and localized Work Demos for Automex English and Infinity English, Dari and Pashto. Publish only media placements on the existing live pages and verify the hero images, service cards and galleries. [SVC-02 and ADM-03](../../requirements/WEBSITE-REQUIREMENTS.md).

**Status** Published and verified on 3 December 2026. [Public checks](../../progress/frontend/website-media.md#cybersecurity-images-published)
