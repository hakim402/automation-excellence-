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
