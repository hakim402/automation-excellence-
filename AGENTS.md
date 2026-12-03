# Automation Excellence agent guide

Automex and Infinity have independently deployable Astro frontends and share one Django backend, one PostgreSQL database, and one Wagtail admin. Use the user's request to determine the task scope and any review checkpoints.

## Start here

Start with the [frontend README](apps/README.md) or [backend README](backend/README.md) for project setup. Use the private requirements, plans, progress, and designs under `documents/` when they are available in your workspace. In a GitHub-only checkout, use the relevant README, source code, and tests. Ask the owner for any missing requirement or design needed to proceed.

1. Check `git status --short --branch`, note existing staged and unstaged work, and read any scoped `AGENTS.md` under the directories you will edit. Preserve changes outside the requested task.
2. Read the relevant website requirements (`documents/requirements/WEBSITE-REQUIREMENTS.md`) and launch checks (`documents/requirements/WEBSITE-REQUIREMENTS.md#6-acceptance-criteria-for-v1`). Identify the requirement IDs, affected brands and languages, and any Owner decisions still pending.
3. Read the matching plan and its latest progress entries. Start with the routes below. Inspect the current code, tests, and configuration to confirm which behavior exists and which checks are still pending.
4. Read the relevant sections of the tech stack (`documents/tech-stack/README.md`), project structure (`documents/tech-stack/PROJECT-STRUCTURE.md`), and implementation guide (`documents/tech-stack/IMPLEMENTATION-GUIDE.md`). Use only the resources that govern the task.

| If you are working on | Open these resources |
|---|---|
| Public Astro pages or shared UI | Frontend v1 plan (`documents/plans/frontend/v1-development.md`), frontend v1 progress (`documents/progress/frontend/v1-development.md`), public route map (`documents/tech-stack/PROJECT-STRUCTURE.md#frontend-pages-and-routes`), and public mockups and page inventory (`documents/designs/public-website/README.md`). |
| Django, Wagtail, PostgreSQL, or backend jobs | Backend v1 plan (`documents/plans/backend/v1-development.md`), backend v1 progress (`documents/progress/backend/v1-development.md`), [local setup and tests](backend/README.md), and [backend tests](backend/tests/). For admin UI, also use the admin design index (`documents/designs/admin-dashboard/README.md`), admin UI plan (`documents/plans/backend/admin-ui-polish.md`), and admin UI progress (`documents/progress/backend/admin-ui-polish.md`). |
| Frontend data, API contracts, media delivery, draft previews, or quote forms | Frontend API integration guide (`documents/packages/api-contract/FRONTEND-INTEGRATION.md`), [TypeScript types](packages/api-contract/src/), [JSON fixtures](packages/api-contract/fixtures/), and [Django v1 routes](backend/api/v1/urls.py). Open both area plans when a frontend and Django are affected. |
| Branding, localized copy, or service content | Brand kit index (`documents/brand-kit/BRAND-GUIDELINES.md`), the applicable Automex (`documents/brand-kit/automex/BRAND-GUIDELINES.md`) or Infinity (`documents/brand-kit/infinity/BRAND-GUIDELINES.md`) guidelines, and the CSS Modules guide (`documents/brand-kit/CSS-MODULES.md`). For offerings and capabilities, consult the service requirements (`documents/requirements/WEBSITE-REQUIREMENTS.md#2-dynamic-service-pages`) and any local source material under `documents/services/`. |
| Deployment, environment configuration, SMTP, backups, or recovery | Operations runbook (`documents/operations/RUNBOOK.md`), [backend setup](backend/README.md), [sanitized environment example](backend/.env.example), and [deployment templates](backend/deploy/). Locate the specific rollout, email, or recovery steps in the backend plans and progress before touching a hosted environment. |

Policy and expected product behavior belong in the requirements. Plans describe how the work will be delivered. Progress records what actually happened. When they differ, confirm the current behavior in code and tests, then update the relevant records within the authorized scope.

## Keep requirements current

- **New requested feature or changed product behavior.** Before coding, add or update the relevant entry in WEBSITE-REQUIREMENTS.md (`documents/requirements/WEBSITE-REQUIREMENTS.md`). This applies to new routes or features and changes to supported brands, locales, workflows, permissions, or API guarantees. Reuse an existing requirement ID where possible. Give a new requirement an unused ID in the matching section, name the affected brands and locales, and describe behavior that can be verified. Link the requirement from the plan and update any affected acceptance checks.
- **Fix to existing behavior.** Link the existing requirement and record the regression in the plan and progress. Update the requirement when the user changes the expected behavior.
- **Open questions and proposals.** Record unresolved product decisions in the plan or the requirements' items to confirm (`documents/requirements/WEBSITE-REQUIREMENTS.md#7-items-to-confirm-before-publication`). Keep proposed behavior separate from accepted scope. Routine refactors, documentation corrections, and repository workflow changes belong in their plan and progress records.

## Where to put plans and progress

| Work | Find or write a plan | Find or write progress |
|---|---|---|
| Public Astro sites and shared frontend components | plans/frontend/ (`documents/plans/frontend/README.md`) | progress/frontend/ (`documents/progress/frontend/README.md`) |
| Django, Wagtail admin, APIs, database, server jobs, and shared repository workflow | plans/backend/ (`documents/plans/backend/README.md`) | progress/backend/ (`documents/progress/backend/README.md`) |

Use the same descriptive lowercase filename for a plan and its progress log, such as `service-directory.md`. Continue the existing feature records for follow-up work. For a new feature spanning frontend and backend, use the same filename in both areas. Cross-link the area records whenever work spans both. Keep a stable step ID between plan and progress.

## Plan, design, implement, and record

1. **Write or update the plan before editing the implementation.** State the goal, scope, affected brands and languages, requirement links, dependencies, and relevant design or API references. Use numbered steps with stable IDs. Give each step its expected behavior, acceptance checks, and status. Record decisions that affect implementation.
2. **Prepare the design for UI changes.** Reuse an existing mockup or layout when it covers the change. Before designing a new public page, add its route and folder to the public design inventory (`documents/designs/public-website/README.md#add-a-feature-page-before-designing-it`). Save public mockups in the documented brand and page folders and new admin mockups under `documents/designs/admin-dashboard/`. Link them from the relevant index and plan. Honor the user's review checkpoints.
3. **Implement through the normal entry points.** Reuse shared code, existing Django/Wagtail workflows, API types, and design components when they fit. Update affected setup instructions, route or design inventories, API examples, fixtures, or operator notes as part of the same change.
4. **Verify the affected workflow.** Use the checks below and the plan's acceptance criteria. Update the plan status, then append a dated progress entry for the same step. Link to the plan and record what changed, the actual commands or manual checks, the environment, results, and anything blocked or still unverified. Use local preview and review links where applicable. Mark work complete when the acceptance checks pass, and distinguish local or synthetic results from staging and production results.
5. **Commit and push the completed change.** Publish the complete verified task, including its tracked documentation, using the workflow below. Keep local records under `documents/`. In the handoff, include the outcome, verification results, remaining work, and the pushed commit or the exact publishing blocker.

## Verify the work

| Change | Check before publishing |
|---|---|
| Public UI or routing | Check desktop and mobile, keyboard focus and navigation, and the affected locale variants. Automex uses English. Infinity defaults to Dari and supports Pashto and English. Verify RTL for Dari and Pashto and LTR for English. |
| Admin, database, or background job | Exercise the actual admin or backend entry point. Check role, brand and locale boundaries, validation, and data consistency. For schema changes, verify the migration and representative existing data on a disposable database. |
| Shared UI or API contract | Update the integration guide, types, fixtures, and relevant tests when wire behavior changes. Check backend contract behavior and both frontend builds when those consumers are present. Record any missing app or integration environment. |
| Documentation, assets, or configuration | Check changed links, examples, and referenced paths. For configuration, verify the affected command or service in the relevant environment. |

Use the brand tokens, existing artwork, and licensed fonts. Keep CSS Modules beside Astro components and use logical CSS properties for RTL layouts. For the shared admin, follow the existing custom templates and make the active brand clear. Keep public data tied to Wagtail publication and verified brand and locale scope. Use approved client content or clearly labeled demo material.

## Commit and push every completed change

1. **Treat publishing as part of the task.** Commit and push each completed, verified change to frontend code, backend code, documentation, assets, or tracked configuration. Use `origin/main` by default and follow any branch the user specifies. A full commit includes all in-scope code, tests, migrations, assets, config examples, and tracked documentation that the task needs. Keep requirements, plans, and progress under `documents/` out of Git.
2. **Review the complete change before committing.** Check [`.gitignore`](.gitignore) and stage only the task's paths, including intended deletions. Preserve unrelated work in the working tree and index. Inspect `git diff --cached --name-status`, `git diff --cached --check`, and the staged diff. Keep real environment files, credentials, private documents, database exports, personal data, and local review captures out of Git. Publish sanitized examples and permitted fixtures.
3. **Commit and push, then verify the destination.** Use a descriptive commit message. Review the commits the push would publish, push the intended branch, and confirm the destination contains the new commit. Check `git status --short --branch` for unrelated or unfinished changes. Report the pushed SHA. If a push is rejected, inspect the remote changes, preserve history, and report the blocker if it cannot be resolved safely. Avoid force-pushing.
4. **Handle read-only and deployment tasks according to scope.** A read-only review needs no commit. Keep private-only settings in their designated local or hosted environment. A push publishes to GitHub. Deploy only when the task authorizes deployment, and follow the operations runbook (`documents/operations/RUNBOOK.md`) for release verification.
