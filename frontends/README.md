# Public frontend setup

Automex and Infinity are independently deployable Astro server apps with separate brands and a shared Django/Wagtail backend. The app workspaces are in `apps/automex/` and `apps/infinity/`. They use one npm lockfile. Run workspace commands from `frontends/` with Node.js 24 (`.nvmrc`). From the repository root, use `npm --prefix frontends` with the same commands.

## Source layout

| Path | What belongs there |
| --- | --- |
| `apps/<brand>/src/pages/` | Astro file routes. Each entry binds its brand to shared renderers or HTTP handlers. |
| `apps/<brand>/src/brand/` | Brand configuration, localized text, theme styles, logos, and Home, service, and video artwork. |
| `apps/<brand>/public/` | Public favicon and Apple touch icon copied into the build. |
| [`config/`](config/) | Shared Astro Node adapter, server environment schema, and preview-session configuration. |
| [`packages/ui/src/site/`](packages/ui/src/site/) | Shared page selection, layout, locale and URL helpers, and language alternates. |
| [`packages/ui/src/server/`](packages/ui/src/server/) | Server-only Django client, page loading, media delivery, previews, inquiries, and sitemap and robots responses. |
| [`packages/ui/src/`](packages/ui/src/) | UI grouped by feature. Services separates detail pages from reusable showcase cards and stages. Shared media tools live in `media/`, project artwork in `work/artwork/`, and shared font files in `assets/fonts/`. |
| [`packages/api-contract/`](packages/api-contract/) | Django API types, transport, and response fixtures. |

| App | npm workspace | Local address | Locales and root redirect | Canonical origin |
| --- | --- | --- | --- | --- |
| Automex | `@automation-excellence/automex` | `http://127.0.0.1:4321` | English (LTR), `/en/` | `https://automex.tech` |
| Infinity | `@automation-excellence/infinity` | `http://127.0.0.1:4322` | Dari and Pashto (RTL), English (LTR), `/prs/` | `https://infinity-solutions.pro` |

## Implemented features

- Localized server-side routing, shared navigation and footer, and a language switcher that uses published translations of the current Infinity page.
- CMS-driven Home pages with Hero, Services, Featured Work, and a Contact call to action. The Hero falls back to brand artwork, and Featured Work appears when Wagtail has published case studies for that locale.
- CMS-driven Services directories with linked service-art heroes, published service cards in editorial order, and on-demand video actions. Each brand supplies its own artwork and reuses its localized Home contact panel and site footer.
- Service and capability pages with full-width published image or video heroes, branded artwork when media is absent, full capability sections in Wagtail order, and approved detail galleries. Quote links open the shared dialog with the service or capability preselected. Contact provides a direct form entry.
- Same-origin `/media/{reference}/` delivery for approved placements. Astro fetches site settings and content from Django on demand. Each app supplies its own canonical URLs, sitemap, robots response, and localized 404 and 503 pages.

## Run with local Django

1. Start PostgreSQL and Django, initialize both brand trees, and publish the pages and media you want to test. [Backend setup](../backend/README.md#local-setup)
2. Install the workspace dependencies and create each app’s local `.env` if it is absent.

   ```sh
   npm ci
   for app in automex infinity; do
     test -e "apps/$app/.env" || install -m 600 "apps/$app/.env.example" "apps/$app/.env"
   done
   ```

3. Use `BACKEND_API_ORIGIN=http://127.0.0.1:8000` in both files. Set `BACKEND_API_TOKEN` in `apps/automex/.env` to the local Django `FRONTEND_AUTOMEX_TOKEN`. Use the local Django `FRONTEND_INFINITY_TOKEN` in `apps/infinity/.env`. Leave `BACKEND_API_SOCKET` unset for local Django over HTTP.
4. Run the two apps in separate terminals.

   ```sh
   npm run dev -w @automation-excellence/automex
   npm run dev -w @automation-excellence/infinity
   ```

## Preview saved drafts locally

Run the Django admin and both frontends against the same local database. The default Wagtail preview targets are Automex on port 4321 and Infinity on port 4322. If the apps use different ports, set `FRONTEND_AUTOMEX_PREVIEW_ORIGIN` and `FRONTEND_INFINITY_PREVIEW_ORIGIN` for Django and restart it.

In the custom admin, open a page, save a draft, and select **Preview**, then **Open preview**. The matching Astro app exchanges the grant and uses a server session to render the saved revision and its draft media. A draft Home video can use a draft Work Demo with a video, poster, and any caption tracks. Open a new preview in the admin after five minutes.

## Runtime configuration

| Setting | Purpose |
| --- | --- |
| `SITE_ORIGIN` | Canonical public origin. Supply it to Astro at build time to override the brand default. |
| `BACKEND_API_ORIGIN` | Django origin without an API path. Use loopback HTTP for local Django or the certificate-verified private HTTPS endpoint for staging. |
| `BACKEND_API_TOKEN` | Matching brand credential for the Astro server. Use a Git-ignored app `.env` or the runtime environment. |
| `BACKEND_API_SOCKET` | Absolute Unix socket path for the private listener or local relay. |
| `BACKEND_API_TIMEOUT_MS` | Optional request timeout in milliseconds. Defaults to `5000`. Use an integer from `1` through `60000`. |
| `NODE_EXTRA_CA_CERTS` | Trusted certificate path supplied in the process environment before Node starts. |

Keep backend credentials in server-only settings and out of `PUBLIC_*` variables, browser output, logs, and Git. The build can run without backend credentials. Set them for the running Astro server to load CMS content.

## Build and run a standalone app

From `frontends/`, run `npm run check` to check both apps and their shared packages, and `npm run build` to build both apps. To build and run only Automex on a separate local port, use the commands below. The loopback `SITE_ORIGIN` makes the standalone preview use its own origin for canonical links and the same-origin quote check. Hosted builds use the brand's public origin.

```sh
SITE_ORIGIN=http://127.0.0.1:4361 npm run build -w @automation-excellence/automex
HOST=127.0.0.1 PORT=4361 npm run start -w @automation-excellence/automex
```

Astro generates a separate `dist/` for each app. The `start` command runs `dist/server/entry.mjs` and serves assets from `dist/client/`. Git ignores `dist/`, `.astro/`, and `node_modules/`. Day-to-day development uses `npm run dev`.

## Working on the frontends

- For a page type change, start in [ContentPage.astro](packages/ui/src/site/ContentPage.astro), then edit the component for that feature. Put typography and artwork specific to one brand in that app’s `src/brand/`.
- Run `npm run check` and `npm run build` from `frontends/`. For shared layout or navigation changes, check desktop and mobile layouts, keyboard navigation, and English LTR plus Dari and Pashto RTL. For CMS integration, use published records and verify that browser requests stay on the frontend origin.
