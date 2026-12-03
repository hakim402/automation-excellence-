# Automation Excellence agent and developer guide

Automex and Infinity have separate Astro frontends and share one Django backend, PostgreSQL database, and Wagtail admin. Automex serves English at `/en/`. Infinity defaults to Dari at `/prs/` and also serves Pashto at `/ps/` and English at `/en/`. Dari and Pashto use RTL. Each frontend can be released independently.

## 1. Start in the right workspace

1. Read the task and any review gate. Run `git status --short --branch`, inspect existing changes, and read any scoped `AGENTS.md` in the directories you will edit. Preserve unrelated work.
2. Use the project README for setup and local commands. Start the backend first for full-stack work. Use Node 24 for the Astro workspace and Python 3.13 with PostgreSQL 17 for the backend. [Frontend README](frontends/README.md) · [Backend README](backend/README.md)
3. If you have the private documentation, open `documents/README.md` for the ordered reading path and `documents/plans/README.md` for the plan and progress index. If you work from GitHub alone, use the routes, code, and tests below. Ask the project owner for any missing requirement, mockup, or operational detail needed for the task.

| Task | Start here in the repository |
|---|---|
| Public routes, layout, or locale messages | [Automex app](frontends/apps/automex/) · [Infinity app](frontends/apps/infinity/) · [Shared Astro UI and assets](frontends/packages/ui/) |
| Django, Wagtail, permissions, or editorial workflows | [Backend setup](backend/README.md) · [Django URL configuration](backend/config/urls.py) · [Wagtail templates](backend/templates/) · [Backend tests](backend/tests/) |
| API, media, previews, or inquiries | [Django v1 routes](backend/api/v1/urls.py) · [TypeScript contract and client](frontends/packages/api-contract/src/) · [Request and response fixtures](frontends/packages/api-contract/fixtures/) |
| Deployment or environment settings | [Sanitized environment example](backend/.env.example) · [Deployment templates](backend/deploy/). Use the private operations runbook before an authorized release. |

## 2. Check requirements and write the plan

1. Identify the affected brands, languages, roles, routes, and data. Where available, read the relevant section of `documents/requirements/WEBSITE-REQUIREMENTS.md`, its acceptance criteria, and the existing plan and progress. Confirm what is implemented against the current checkout. Historical progress records describe the environment tested at the time.
2. Before implementing a new feature or changing expected behavior, update the appropriate private requirement, reusing the existing requirement ID where possible. Name the affected brands, languages, permissions, and verifiable outcome. For a regression, link the existing requirement. Record unresolved product decisions and keep proposed behavior out of accepted scope.
3. Write or update the plan before changing code. Include numbered steps, references, acceptance checks, dependencies, and review checkpoints. Use matching filenames under `documents/plans/frontend/` and `documents/progress/frontend/` for Astro and shared UI, or under the corresponding backend folders for Django, admin, API, or operations. Cross-link work that spans both. If the private folder is unavailable, keep the plan, checks, and pending requirements in the task record or pull request using shareable details.

## 3. Implement through existing workflows

- Reuse components and CSS Modules in `frontends/packages/ui/` when both sites share behavior. Keep locale resolution and server API access at the route boundary. Use brand tokens, logical CSS properties, approved designs, and meaningful labels.
- Keep the custom admin templates and use existing Wagtail views, forms, revisions, and permissions. Check both brand and role for counts, list pages, record URLs, actions, and media. Preserve the current public revision when staff save a draft. Use the existing Save draft, Publish, and Unpublish flow.
- Keep backend credentials and preview grants server-side. Preserve brand and locale boundaries for published content, private media, draft previews, and inquiries. When a wire contract changes, update both consumers, types, fixtures, and the relevant contract checks.
- For UI work, use the closest approved public or admin mockup available locally. Record each completed step in the matching progress log with its ID, changes, checks, results, and pending work.

## 4. Verify the work

| Change | Checks |
|---|---|
| Astro or shared UI | Run `npm run check` and `npm run build` from `frontends/`. Exercise affected routes at desktop and mobile widths and test keyboard navigation. Verify English LTR and, when Infinity is affected, Dari and Pashto RTL. |
| Django, Wagtail, or database | Run `.venv/bin/python manage.py check` and the relevant `manage.py test` targets from `backend/`. Use a disposable PostgreSQL test database. For schema changes, check migration drift and exercise representative existing data. |
| Publishing, media, or API | Exercise the real entry point with scoped records. Verify relevant draft and live behavior, cross-brand and cross-role denials, media revocation, and both frontend builds when the shared contract changes. |
| Docs or operations | Resolve changed links and check commands against their entry points. Report checks as local, staging, or production and record anything left unverified. |

## 5. Commit, push, and hand off

1. Review [the ignore rules](.gitignore), stage the full in-scope tracked change, and inspect `git diff --cached --name-status` and `git diff --cached --check`. Keep `documents/`, local environment files, credentials, private assets, database exports, and personal data out of Git. Keep the project READMEs and this guide tracked.
2. Commit each completed change and push the intended branch. Use `origin/main` by default and follow any branch the owner specifies. Inspect the commits the push will publish, preserve unrelated local commits, and confirm the intended SHA reached the remote. A deployment requires separate authorization.
3. Report what changed, the checks and their environments, any remaining work, and the verified commit or publishing blocker.
