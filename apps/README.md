# Public frontend setup

Automex and Infinity are independently deployable Astro server apps with separate brands and a shared Django/Wagtail backend. They use one npm lockfile. Run workspace commands from the repository root with Node.js 24 (`.nvmrc`).

Both apps import fonts, styles, and artwork from the local `brand-kit/` directory. Supply the appropriate local brand kit at the repository root before checking, building, or starting the apps from a fresh checkout. Git ignores `brand-kit/` and the source media directory `assets/`.

| App | npm workspace | Local address | Locales and root redirect | Canonical origin |
| --- | --- | --- | --- | --- |
| Automex | `@automation-excellence/automex` | `http://127.0.0.1:4321` | English (LTR), `/en/` | `https://automex.tech` |
| Infinity | `@automation-excellence/infinity` | `http://127.0.0.1:4322` | Dari and Pashto (RTL), English (LTR), `/prs/` | `https://infinity-solutions.pro` |

## Implemented features

- Localized server-side routing, shared navigation and footer, and a language switcher that uses published translations of the current Infinity page.
- CMS-driven Home pages with Hero, Services, Featured Work, and a Contact call to action. The Hero falls back to brand artwork, and Featured Work appears when Wagtail has published case studies for that locale.
- CMS-driven Services directories with linked service-art heroes, six service cards in publication order, and on-demand video actions. Each brand supplies its own artwork and reuses its localized Home contact panel and site footer.
- Service and capability pages with full-width published image or video heroes, branded artwork when media is absent, full capability sections in Wagtail order, and approved detail galleries. Quote links carry the current selection to Contact for the FE-07 form.
- Same-origin `/media/[reference]` delivery for approved placements. The frontend fetches site settings and page data server-side and renders published changes on subsequent requests.

Use the frontend plan for the scope of interior pages, inquiry forms, previews, and release acceptance. [Frontend plan](../plans/frontend/v1-development.md) · [Verification history](../progress/frontend/v1-development.md)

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

## Test with the private staging API

This workflow requires the authorized `vps-automex` SSH alias, Python 3 on the development machine, and `/usr/bin/nc` on the VPS. Public requests to staging `/api/v1/` return `404`. The relay uses an owner-only local Unix socket and the existing SSH login. Node uses the staging certificate to verify TLS, and each Astro server uses its own brand credential. [VPS runbook](../operations/RUNBOOK.md#automex-vps-staging-instance) · [API integration guide](../packages/api-contract/FRONTEND-INTEGRATION.md)

In a terminal, start the relay and keep it running. Copy the printed relay directory for the next step.

```sh
(
  set -eu
  umask 077
  relay_dir=$(mktemp -d /tmp/ae-vps-api.XXXXXX)
  cleanup() {
    ssh -S "$relay_dir/ssh" -O exit vps-automex >/dev/null 2>&1 || true
    rm -f "$relay_dir/ssh" "$relay_dir/api.sock" "$relay_dir/api.crt.pem"
    rmdir "$relay_dir"
  }
  trap cleanup EXIT
  ssh -fMN -S "$relay_dir/ssh" -o BatchMode=yes -o ConnectTimeout=10 vps-automex
  ssh -T -S "$relay_dir/ssh" -o BatchMode=yes vps-automex \
    'cat "$HOME/apps/automation-excellence/shared/tls/api-crt.pem"' > "$relay_dir/api.crt.pem"
  python3 - "$relay_dir" <<'PY'
from pathlib import Path
import socketserver
import subprocess
import sys

directory = Path(sys.argv[1])

class Relay(socketserver.BaseRequestHandler):
    def handle(self):
        subprocess.run(
            ["ssh", "-T", "-S", str(directory / "ssh"), "-o", "BatchMode=yes", "vps-automex",
             'exec /usr/bin/nc -N -U "$HOME/apps/automation-excellence/shared/run/private-api.sock"'],
            stdin=self.request, stdout=self.request,
        )

class RelayServer(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True

with RelayServer(str(directory / "api.sock"), Relay) as server:
    print(f"Relay directory: {directory}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
PY
)
```

Run the following from the repository root in a separate terminal and paste the printed relay directory when prompted. For Infinity, set `app=infinity`, `port=4342`, and `token_key=FRONTEND_INFINITY_TOKEN`. Each invocation passes its credential directly to the Astro server process.

```sh
(
  set -eu
  printf 'Relay directory printed by the first terminal: '
  IFS= read -r relay_dir
  if [ ! -S "$relay_dir/api.sock" ] || [ ! -r "$relay_dir/api.crt.pem" ]; then
    printf 'Start the relay and enter its current directory.\n' >&2
    exit 1
  fi
  curl -fsS --max-time 15 --unix-socket "$relay_dir/api.sock" \
    --cacert "$relay_dir/api.crt.pem" -o /dev/null https://api.automex.tech/readyz/
  app=automex
  port=4341
  token_key=FRONTEND_AUTOMEX_TOKEN
  token=$(ssh -T -S "$relay_dir/ssh" -o BatchMode=yes vps-automex \
    "sed -n 's/^$token_key=//p' \"\$HOME/apps/automation-excellence/shared/web.env\"")
  if [ -z "$token" ]; then
    printf 'Missing staging credential for %s\n' "$app" >&2
    exit 1
  fi
  BACKEND_API_ORIGIN=https://api.automex.tech \
  BACKEND_API_SOCKET="$relay_dir/api.sock" \
  BACKEND_API_TOKEN="$token" \
  BACKEND_API_TIMEOUT_MS=25000 \
  NODE_EXTRA_CA_CERTS="$relay_dir/api.crt.pem" \
    npm run dev -w "@automation-excellence/$app" -- --host 127.0.0.1 --port "$port"
)
```

Open Automex on [port 4341 in English](http://127.0.0.1:4341/en/) and Infinity on port 4342 in [Dari](http://127.0.0.1:4342/prs/), [Pashto](http://127.0.0.1:4342/ps/), or [English](http://127.0.0.1:4342/en/). Choose free loopback ports if those are already in use. Stop the Astro processes and the relay with `Ctrl+C` in their terminals.

If a page returns `503`, check the relay and certificate first. Each relay restart prints a new directory. Restart both Astro apps with that directory. A healthy private listener returns `{"status":"ready"}`. An API `401` calls for checking the app’s credential. A `403` calls for checking the brand and locale.

```sh
relay_dir=/tmp/ae-vps-api.REPLACE_WITH_PRINTED_SUFFIX
curl -fsS --max-time 15 --unix-socket "$relay_dir/api.sock" \
  --cacert "$relay_dir/api.crt.pem" https://api.automex.tech/readyz/
```

## Configuration and builds

| Setting | Purpose |
| --- | --- |
| `SITE_ORIGIN` | Canonical public origin. Supply it to Astro at build time to override the brand default. |
| `BACKEND_API_ORIGIN` | Django origin without an API path. Use loopback HTTP for local Django or the certificate-verified private HTTPS endpoint for staging. |
| `BACKEND_API_TOKEN` | Matching brand credential for the Astro server. Use a Git-ignored app `.env` or the runtime environment. |
| `BACKEND_API_SOCKET` | Absolute Unix socket path for the private listener or local relay. |
| `BACKEND_API_TIMEOUT_MS` | Optional request timeout in milliseconds. Defaults to `5000`. Use an integer from `1` through `60000`. |
| `NODE_EXTRA_CA_CERTS` | Trusted certificate path supplied in the process environment before Node starts. |

Keep backend credentials in server-only settings and out of `PUBLIC_*` variables, browser output, logs, and Git. The build can run without runtime API values. To build and run a standalone app, use its own workspace and port. This example starts Automex.

```sh
npm run build -w @automation-excellence/automex
HOST=127.0.0.1 PORT=4321 npm run start -w @automation-excellence/automex
```

## Working on the frontends

- Use each app’s `src/pages/`, `src/i18n/`, and `src/server/api.ts` for brand routing, locales, and server configuration. Put reusable UI in [packages/ui](../packages/ui/) and API types and fixtures in [packages/api-contract](../packages/api-contract/).
- Read the [agent guide](../AGENTS.md), [requirements](../requirements/WEBSITE-REQUIREMENTS.md), [frontend plan](../plans/frontend/v1-development.md), and [progress](../progress/frontend/v1-development.md) before editing. Use the [Home design patterns and review URLs](../designs/public-website/README.md#reuse-the-home-design-patterns) and [CSS Modules guide](../brand-kit/CSS-MODULES.md#reuse-shared-components) when changing the UI.
- Run `npm run check` and `npm run build` from the root. For shared layout or navigation changes, check desktop and mobile layouts, keyboard navigation, and English LTR plus Dari and Pashto RTL. For CMS integration, use published records and verify that browser requests stay on the frontend origin. Record the actual checks and follow the repository’s publishing workflow.
