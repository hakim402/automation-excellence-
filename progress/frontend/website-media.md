# Website media progress

[Website media plan](../../plans/frontend/website-media.md)

## 2026-12-01 · FE-MEDIA-01 · Images ready for editorial review

- Generated seven case study cover illustrations, one SEO work example illustration, and one marketing reel concept poster with built-in ImageGen. Saved all nine files under [website media](../../assets/website-media/). The [subject prompts](../../plans/frontend/website-media.md#2-imagegen-prompts) are recorded for future revisions.
- Encoded the originals with `cwebp -q 88 -m 6`. Verified the format and 1672 × 941 dimensions with `file`. Opened a 400 × 225 thumbnail of each image in a contact sheet and checked the subject, composition, and absence of client marks, readable text, and performance claims.
- Uploaded nine images to each staging Wagtail library. Verified each title appeared exactly once in its brand and showed `image/webp`. Searching `Case Study Cover Illustration` returned seven images in each library. [Automex Media Library](https://api.automex.tech/admin/workspace/lists/media/?brand=automex) · [Infinity Media Library](https://api.automex.tech/admin/workspace/lists/media/?brand=infinity)
- Editorial review, page placements, and reel delivery remain pending. Use the concept poster for review until the source reel is supplied. The user confirmed that frontend implementation follows completion of the site content and media.

## 2026-12-01 · FE-MEDIA-02 · Draft media placements verified

- Uploaded the two existing 1254 × 1254 hero images in the staging Wagtail admin. Each brand has one hero asset in its Media Library. Created 36 localized Work Demo drafts with captions, alternative text for informative images, and decorative settings for the Home artwork.
- Saved each placement from its Wagtail editor and checked the selected record after reload. The [Automex](https://api.automex.tech/admin/workspace/lists/demos/?brand=automex) and [Infinity](https://api.automex.tech/admin/workspace/lists/demos/?brand=infinity) Work Demos are searchable by project and language.
- A read-only Django ORM audit on staging checked the latest page and Work Demo revisions. Each of the four brand and language combinations has seven case study covers, one SEO example, and one Home hero. All 36 placements point to a draft Work Demo in the matching brand and language with an image from that brand library.
- The marketing reel and its poster placement await the source video. Public frontend media playback is a later release check.

## 2026-12-02 · FE-MEDIA-03 · Video draft placements verified

- Matched Automex’s two uploaded MP4s by SHA-256 to the local 1920 × 1080 landscape clip and 720 × 1280 portrait clip numbered 4. Copied both originals into Infinity’s Media Library with orientation-specific titles. FFmpeg fully decoded both clips. Both have audio tracks.
- Created four scoped Work Demo drafts with localized captions identifying the clips as automotive video production samples. Saved the combined demo as Featured video with landscape first on 24 service drafts and appended it to 156 capability galleries and 28 case study galleries. A fresh read-only staging audit verified 52 updated drafts per scope and checked the retained live revisions, covers, SEO images, and existing website service hero.
- The current Astro case study template renders rich text and omits the gallery returned by the backend. The service layout uses Featured video as its hero fallback. The existing Automex web service image hero takes precedence. The service API exposes the first clip from the Featured video slot. Audio review remains open. The Work Demo drafts flag the audio for caption review. Twenty case study versions still lack client publication permission, and neither brand has an active inquiry notification recipient.
- Both Astro apps passed `npm run check` and `npm run build` on Node 22.16.0. Django's system check, `makemigrations --check --dry-run`, and all 52 backend tests passed using disposable PostgreSQL 17.

## 2026-12-02 · FE-MEDIA-04 · Local video library import verified

- Decoded all six source MP4s with `ffmpeg -v error -xerror`. Matched the two previous uploads per brand by SHA-256 and uploaded four remaining portrait clips per brand through Wagtail's media creation service. Use `Pet Carrier` to search for the newly uploaded samples in the [Automex](https://api.automex.tech/admin/workspace/lists/media/?brand=automex&kind=video) and [Infinity](https://api.automex.tech/admin/workspace/lists/media/?brand=infinity&kind=video) libraries.
- A fresh read-only staging check matched all six local hashes to exactly one stored MP4 per brand. The four new clips remain library assets awaiting placement.
- Added `/assets/website-video/` to `.gitignore`. Verified that `git check-ignore` matched all six files and `git ls-files` returned no tracked videos under that path.

## 2026-12-02 · FE-MEDIA-05 · Eligible page revisions published

- Extracted the two soundtracks locally with FFmpeg. Whisper classified each 10-second track as music in both automatic-language and English passes. Silero found no sustained speech. The longest above-threshold region was 64 ms in the portrait clip. Set the four Work Demo revisions to reflect the audio review and kept the original audio.
- Used Wagtail’s standard draft, submit, and approve services to publish four Work Demos, 24 service updates, 156 capability updates, and eight case study updates. The other 24 eligible pages already had their latest revisions live. Five client projects still lack publication permission, leaving 20 case study versions in draft.
- A fresh read-only staging audit verified 53 current live page revisions in each of the four scopes. The scoped Django API returned representative service, SEO, and case study video metadata, and authenticated media HEAD requests resolved all 20 sampled references. This verifies the backend. The Astro case study gallery rendering gap recorded in FE-MEDIA-03 remains open.

## 2026-12-02 · FE-MEDIA-06 · Automex marketing exports organized

- Reviewed 17 JPEGs and frames from ten 720p H.264 MP4s. All ten clips decoded with `ffmpeg -v error -xerror`. Organized the 16 selected images and nine videos in the service and eight capability folders under [`assets/Digital Marketing & SEO`](<../../assets/Digital Marketing & SEO>). Each capability has a deliverable image and a demo clip. Seven also have a separate preview illustration.
- Moved the alternate branding sheet and alternate coffee ad into the Git-ignored local archive `assets/Digital Marketing & SEO - unused/`. Kept the coffee ad that matches the storyboard’s imagery. Verified all moved files against their source SHA-256 hashes, validated the final JPEGs, and checked that Git ignores all MP4s and the archive.
- Editorial review before Wagtail placement should address the generated search results and Google mark in the service reel and the storyboard’s 30-second label for the 10-second clip. The supplied set contains landscape clips and no portrait reel. No Wagtail content was changed.

## 2026-12-02 · FE-MEDIA-07 · Automex marketing and website media drafts verified

- Uploaded 23 images and 16 videos from the selected local sets to Automex’s Wagtail Media Library. Used unique titles with spaces, including `Marketing Reel Poster`, `SEO Audit Demo`, and `Store Catalog and Cart`. Verified every original by SHA-256 and checked the image renditions. Screened the clip audio and added a locally transcribed English WebVTT track named `Marketing Report Captions` for the narrated reporting clip.
- Saved 23 English Work Demo drafts and 16 page drafts through the normal media and revision services. The two service drafts have reels in Hero media and Featured video. All 14 capability drafts have their own hero, parent-service preview, and gallery image and video. Videos have posters and informative images have alternative text. Replaced the unrelated material in the requested draft placements. The comparison of live page IDs, revision IDs, and media slots matched before and after. Infinity media records also matched before and after.
- Redeemed previews for all 16 saved revisions and verified 79 scoped media requests across videos, images, posters, and the caption track. The API rejected the same references without a preview grant and under Infinity’s credential. The [plan](../../plans/frontend/website-media.md#automex-marketing-and-website-media-drafts) is complete for draft placement. The existing editorial review points for the service reel and storyboard remain open before publication.

## 2026-12-02 · FE-MEDIA-08 · Automex marketing and web media published

- Published the 23 exact Work Demo revisions, followed by the two Automex English service revisions and their 14 capability revisions. Used the Wagtail publication service in one transaction. Checked demo labels, informative image alternatives, caption requirements, and live revision IDs. Unrelated page and demo revision snapshots matched before and after.
- Verified both service reels, all 14 capability previews and galleries, and the reporting caption track through the scoped API. Public HTTPS returned 200 on all 16 pages and included the expected media in the page markup. All 79 published media URLs returned 206 with their expected content types. The scoped API rejected the Automex references under Infinity’s credential.
- Chrome at 1280px and 390px loaded the posters and played and sought both service reels, the E-commerce demo, and the Marketing Analytics demo. The reporting clip’s English WebVTT cues loaded at both widths. The owner’s publication request used the reviewed drafts as supplied. The marketing reel’s generated search screen and the storyboard’s duration label remain visible in their source assets.

## 2026-12-02 · FE-MEDIA-09 · Infinity marketing and website media drafts verified

- Copied 23 images, 16 videos and the English reporting caption track into Infinity’s library using the existing upload service. The originals matched the Automex SHA-256 inventory. Added separate Dari and Pashto WebVTT tracks. The 42 assets use short titles with spaces and are available across the three Infinity locales.
- Saved 69 Work Demo drafts and 48 page drafts in Infinity English, Dari and Pashto. Each service has a hero reel with a poster. Each capability has a hero, a preview on the parent service, and an illustrated walkthrough in its gallery. Localized demo titles, captions and alternative text. The original SEO illustration follows the new gallery example in each language. The Automex library and existing live revision IDs matched before and after.
- Verified all 48 draft previews and 242 scoped media responses, including 54 video placements, 183 image or poster placements and five caption track references. Verified LTR and RTL metadata, preserved the prior live revisions and confirmed that the media requests require an authorized preview grant from Infinity. [Plan](../../plans/frontend/website-media.md#infinity-marketing-and-website-media-drafts)

## 2026-12-02 · FE-MEDIA-10 · Infinity marketing and web media published

- Published 69 Work Demo revisions, then 48 Infinity page revisions in English, Dari and Pashto through Wagtail in one transaction. The two services and 14 capabilities in each locale are on the verified revisions. The prior SEO illustrations remain as additional examples. Unrelated page and Work Demo revision snapshots matched before and after.
- All 48 public pages returned HTTP 200 with the expected hero and gallery references. All 242 media references returned HTTP 206 with the expected content types. Verified LTR for English and RTL for Dari and Pashto. The public media proxies rejected the sampled wrong-brand and wrong-language requests.
- Chrome at 1280px for English and 390px for Dari and Pashto loaded posters and played and sought both service reels and the Marketing Analytics demo in every locale. Each reporting caption track loaded in the corresponding locale. The original footage and its English audio were reused.

## Software Development images published

**2026-12-03 · FE-MEDIA-11.** Saved seven landscape WebPs and their generation prompts under the ignored local folder `assets/Software Development/`. A fictional lighting workshop illustrates the parent service and six capabilities. Wagtail holds seven hash-verified images per brand. Each of the 28 published Work Demos has a caption and image alternative for its locale. Published the four service heroes and 24 capability heroes, parent previews and gallery entries. All 28 target pages had empty media slots and matching latest and live revisions before this update.

Checked all 28 public routes and 76 placements against their expected image references. All routes returned HTTP 200, all image range requests returned WebP bytes and HTTP 206, and document direction matched each locale. Chromium also scrolled to and decoded the service hero, all six cards and the API integration hero and gallery on both English sites at 1280 px and Infinity Dari and Pashto at 390 px. Screens inside the shared artwork use the original interface language. [Media plan](../../plans/frontend/website-media.md#software-development-service-images)

## Mobile App Development images published

**2026-12-03 · FE-MEDIA-12.** Saved eight landscape WebPs and the generation prompts under the Git-ignored `assets/Mobile App Development/` folder. A fictional property-services company illustrates mobile service design, iOS booking, Android repair requests, a cross-platform entry pass, parcel pickup, field inspections, delivery routing and apartment viewings.

Uploaded eight hash-verified originals per brand. Published 32 localized Work Demos and 32 pages through the Wagtail publication workflow. The four service heroes and 28 capability heroes, service previews and gallery entries were previously empty. Verified their live revisions, 32 HTTP 200 public routes, all 88 image placements with valid WebP range responses, language direction and localized image alternatives. Chromium decoded the service hero, all seven cards and the Field Service Apps hero and gallery for both English sites at 1280 px and for Infinity Dari and Pashto at 390 px. [Media plan](../../plans/frontend/website-media.md#mobile-app-development-service-images)

## AI and Automation images published

**2026-12-03 · FE-MEDIA-13.** Saved seven landscape WebPs and their prompts in the Git-ignored `assets/AI & Automation/` folder. A fictional bicycle shop demonstrates chatbot support, fleet inquiry qualification, repair booking, pickup notifications, CRM callbacks and parts approvals.

Verified the original file hashes in each brand library. Published 28 localized Work Demos and 28 service or capability page revisions through Wagtail. All target media slots were empty and the live and latest revisions matched before publication. All 28 public routes returned HTTP 200 and all 76 expected placements delivered valid WebP range responses. Checked text direction and image alternatives. Chromium decoded the service heroes, six capability cards and chatbot detail heroes and galleries on the two English sites at 1280 px and Infinity Dari and Pashto at 390 px. [Media plan](../../plans/frontend/website-media.md#ai-and-automation-service-images)

## Cybersecurity images published

**2026-12-03 · FE-MEDIA-14.** Confirmed that each brand already published the service and six capabilities in its supported languages. All 28 pages had empty media slots and matching live and latest revisions. Saved seven WebPs and their generation prompts in the Git-ignored `assets/Cybersecurity/` folder. A fictional architecture studio illustrates risk priorities, a redacted findings summary, vulnerability ranking, control evidence, a readiness gap, monitoring and a response exercise.

Verified original file hashes in both libraries and published 28 localized Work Demos as samples. Published and checked their page placements through Wagtail. All 28 public routes returned HTTP 200 and all 76 expected image placements delivered WebP bytes via range requests. Checked language direction and image alternatives. Chromium rendered the service heroes, six capability cards and penetration testing heroes and galleries on both English sites at 1280 px and Infinity Dari and Pashto at 390 px. [Media plan](../../plans/frontend/website-media.md#cybersecurity-service-images)
