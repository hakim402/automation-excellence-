# Automation Excellence agent guide

Read this file when starting work in the project. Use the current user request to determine the scope. Automex and Infinity have independent public frontends and share one Django backend, PostgreSQL database, and Wagtail admin.

## Read before starting

1. Read the relevant sections of the [website requirements](requirements/WEBSITE-REQUIREMENTS.md). Use the files in `services/` when working on the service catalog or capability content.
2. Read the matching records in [frontend plans](plans/frontend/README.md), [backend plans](plans/backend/README.md), [frontend progress](progress/frontend/README.md), and [backend progress](progress/backend/README.md). Check the current files to confirm what is implemented and what is still open.
3. Read the sections of the [tech stack](tech-stack/README.md), [project structure](tech-stack/PROJECT-STRUCTURE.md), and [implementation guide](tech-stack/IMPLEMENTATION-GUIDE.md) that govern the feature.
4. For interface work, open the relevant [public website mockups](designs/public-website/README.md) or [shared admin mockups](designs/admin-dashboard/README.md). Read the [brand kit index](brand-kit/BRAND-GUIDELINES.md), the relevant brand guidelines, and the [CSS Modules guide](brand-kit/CSS-MODULES.md).

## Where to put plans and progress

| Work | Plan | Progress |
|---|---|---|
| Public Astro sites and shared frontend components | `plans/frontend/<feature>.md` | `progress/frontend/<feature>.md` |
| Django, Wagtail admin, APIs, database, and server jobs | `plans/backend/<feature>.md` | `progress/backend/<feature>.md` |

Use the same descriptive lowercase filename in the plan and progress folders, for example `service-directory.md`. If work spans both areas, use that filename in both and link the related records. Continue existing records for follow-up steps on the same feature.

## Plan, design, develop, record

1. **Write the plan before coding.** Create or update the relevant plan file for each new feature or development step. Record the goal, affected brands and languages, relevant requirement IDs, design references, dependencies, and acceptance criteria. Use numbered steps with stable IDs. For each step, describe the expected behavior and how to verify it. Record any unresolved decision that changes implementation.
2. **Prepare the design when the step changes the UI.** Follow the [public design guide](designs/public-website/README.md) or use the relevant [admin reference](designs/admin-dashboard/README.md). Reuse an existing layout when it covers the change. If the feature needs a new public page, add its route and design folder to the public design inventory before creating the mockup. Save new public mockups under the documented brand and page folder, then link them in the plan. Save new shared admin mockups under `designs/admin-dashboard/` and link them in its index. Follow the user's design review sequence when they specify one.
3. **Develop the current step.** Check its normal entry points and reuse project conventions and existing components. Keep work within the requested scope. A request for a plan or design authorizes that deliverable. When the user asks to develop a feature, proceed through the planned steps and their checks.
4. **Verify and record the step before moving on.** Append a dated entry to the matching progress file with the same step ID and a link to the plan. Record what changed, the checks actually run and their results, and anything blocked or still unverified. Update the step status in the plan. Record partial work as in progress or blocked until its acceptance criteria are met.

### Plan file format

Use a feature title, scope and requirement links, then a numbered list of steps. A step entry should include its ID, expected behavior, dependencies or design references when relevant, acceptance check, and status.

### Progress file format

Link the plan at the top. Add one entry per attempted or completed step. Include the date, step ID, status, change summary, verification and results, and any remaining work or blocker. Link the relevant files or mockups so the next agent can pick up the work.

## Repository publishing

- Review [`.gitignore`](.gitignore) before staging any frontend or backend change. Keep real environment files, credentials, private documents, database exports, and local review captures out of Git. Publish only sanitized configuration examples and synthetic fixtures.
- Stage the files for the verified change and inspect the staged paths and diff for secrets or private data. Include the matching plan and progress updates.
- Commit each verified frontend or backend change and push it to GitHub. Use `origin/main` unless the user specifies a different branch. Preserve unrelated work and report any commit or push blocker.

## Development rules

- Keep Automex and Infinity independently deployable. Both use the shared backend, with server-side brand and locale checks for content, previews, media, inquiries, and staff access. Keep shared API changes compatible with both frontends.
- Use English for Automex. Use Dari by default for Infinity and support Pashto and English. Use RTL layout and logical CSS properties for Dari and Pashto. Check navigation, form text, and mixed-direction text when those parts change.
- Use the brand token files and CSS Modules beside Astro components. Use the existing brand artwork and licensed fonts. For shared admin work, follow the project's glass-panel mockups and keep the active brand clear.
- Keep service pages, capabilities, demo media, and translations editable in Wagtail. Public routes and listings should reflect the approved brand, locale, and publication state. Use verified client content or clearly labeled demo material.
- Verify through the affected website or admin workflow. Check both frontend builds when shared UI or API contracts change. For public UI changes, review desktop and mobile and check relevant Infinity languages. For backend changes, check permission boundaries, validation, and data consistency as applicable.
