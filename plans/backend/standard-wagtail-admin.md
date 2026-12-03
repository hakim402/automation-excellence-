# Standard Wagtail admin for Automex and Infinity

**Status** Implemented and verified locally. See the [progress log](../../progress/backend/standard-wagtail-admin.md).

Use Wagtail's standard admin shell and controls for both brands. Preserve existing revision data, safe deletion, publication rules, media access, and brand and locale permissions. Public site styling stays in the Astro frontends.

1. **WA-01 · Standard admin shell.** Restore Wagtail sign-in, account, and dashboard styling. Make scoped editorial routes accessible from Wagtail's menus. Move their shared shell to Wagtail's base template and remove the old shell assets and components where unused. Verify sign-in and both workspaces.
2. **WA-02 · Owner editorial operations.** Keep the existing page, service, capability, work, media, and settings entry points under the standard shell. Consolidate their controls around Wagtail patterns. Exercise Owner create, read, update, delete, save draft, publish, and unpublish. Verify draft changes leave the live revision in place and check least-privilege brand isolation.
3. **WA-03 · Media chooser.** Provide a Wagtail-style dialog to select or upload an authorized brand asset from the editor. Preserve placement-specific captions and validation. Verify image and video upload, selection, cancellation, keyboard controls, and wrong-brand rejection.
4. **WA-04 · Home hero video.** Expose the Home hero placement clearly in the editor. Reuse the existing media model, poster and caption rules, draft and live behavior, and on-demand playback in both frontends. Verify a still image, a captioned video, and no selected media.
5. **WA-05 · Local review.** Run the shared admin and both frontends locally. Check Automex English and Infinity English, Dari, and Pashto, and give the Owner preview addresses.

Record verification for each completed step, then commit and push only its changes before proceeding. Keep existing unrelated frontend changes out of these commits. Production deployment is a separate step.
