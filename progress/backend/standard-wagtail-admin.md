# Standard Wagtail admin progress

## 2026-12-03 · WA-01 · Standard shell

Restored Wagtail sign-in, password reset, account, sidebar, messages, and button and table styles. Moved brand-scoped workflows into the Wagtail shell and retained the standard controls for switching workspaces. Removed the branded shell, sign-in and dashboard templates and styles. Kept a small layout stylesheet for the scoped forms.

Local Django system checks passed. Chromium signed in as the fixture Owner, switched both brands, loaded each scoped page list, and opened each Owner editor with the Publish control.

## 2026-12-03 · WA-02 · Owner editorial operations

The scoped editors retain the revision-aware actions in the standard Wagtail shell. Removed the unused account adapter and fixed a list context name that conflicted with Wagtail's locale object. Verified create, read, draft update, direct publish, unpublish, and confirmed deletion as Owner for both brands using disposable records. All 29 editorial, publishing, deletion, brand scope, and authentication tests passed.

## 2026-12-03 · WA-03 · In-editor media upload

Extended the shared chooser to upload and select assets from the authorized brand. The native dialog retains search, preview, cancellation, and placement-specific selection. The upload uses the existing asset pipeline and validates the field's media type before storing. Chromium verified uploads and selection from both brands' demo editors, including Escape dismissal. All 11 private media tests passed, including wrong-brand and wrong-type upload checks.

## 2026-12-03 · WA-04 · Home hero video

Opened the Hero section by default and reused the service video placement controls for Home. Uploaded videos save as a linked Work Demo draft. Reviewed demos can be selected and published directly. The existing frontend player uses the published poster, captions and on-demand playback.

All 41 scoped editorial, media, deletion, publishing, brand access and authentication tests passed. The new Home regression verifies draft isolation, poster and captions, and HTTP range delivery after publish. Chromium verified local Automex English and Infinity Pashto video playback after clicking, Infinity Dari still artwork and the unconfigured Infinity English fallback.

## 2026-12-03 · WA-05 · Local review

Checked desktop and mobile Wagtail sign-in, sidebar, both brand workspaces and their Home editors. Fixed editor icon sizing and responsive fields. Scoped list search remains available from the sidebar destinations. Reviewed the local frontends with sample content in Automex English and Infinity English, Dari, and Pashto.

- [Wagtail admin](http://127.0.0.1:8000/admin/)
- [Automex](http://127.0.0.1:4351/en/)
- Infinity [English](http://127.0.0.1:4352/en/), [Dari](http://127.0.0.1:4352/prs/), and [Pashto](http://127.0.0.1:4352/ps/)
