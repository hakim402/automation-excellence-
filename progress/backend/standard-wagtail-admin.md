# Standard Wagtail admin progress

## 2026-12-03 · WA-01 · Standard shell

Restored Wagtail sign-in, password reset, account, sidebar, messages, and button and table styles. Moved brand-scoped workflows into the Wagtail shell and retained the standard controls for switching workspaces. Removed the branded shell, sign-in and dashboard templates and styles. Kept a small layout stylesheet for the scoped forms.

Local Django system checks passed. Chromium signed in as the fixture Owner, switched both brands, loaded each scoped page list, and opened each Owner editor with the Publish control.

## 2026-12-03 · WA-02 · Owner editorial operations

The scoped editors retain the revision-aware actions in the standard Wagtail shell. Removed the unused account adapter and fixed a list context name that conflicted with Wagtail's locale object. Verified create, read, draft update, direct publish, unpublish, and confirmed deletion as Owner for both brands using disposable records. All 29 editorial, publishing, deletion, brand scope, and authentication tests passed.

## 2026-12-03 · WA-03 · In-editor media upload

Extended the shared chooser to upload and select assets from the authorized brand. The native dialog retains search, preview, cancellation, and placement-specific selection. The upload uses the existing asset pipeline and validates the field's media type before storing. Chromium verified uploads and selection from both brands' demo editors, including Escape dismissal. All 11 private media tests passed, including wrong-brand and wrong-type upload checks.
