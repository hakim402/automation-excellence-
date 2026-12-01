# Public frontend setup

The Automex and Infinity apps share an npm lockfile and build into separate Node server artifacts. Use Node.js 24 from the workspace root.

```sh
npm ci
npm run check
```

| App | Workspace | Local development | Default canonical origin |
|---|---|---|---|
| Automex | `@automation-excellence/automex` | `http://127.0.0.1:4321` | `https://automex.tech` |
| Infinity | `@automation-excellence/infinity` | `http://127.0.0.1:4322` | `https://infinity-solutions.pro` |

Copy each app's `.env.example` to `.env` in that app and configure the matching Django frontend token. The local Django origin is `http://127.0.0.1:8000`. Run each development server in its own terminal. [Backend setup](../backend/README.md#local-setup)

```sh
npm run dev -w @automation-excellence/automex
npm run dev -w @automation-excellence/infinity
```

Build and start one app at a time with its own configuration. Substitute the other workspace name and port to run Infinity.

```sh
npm run build -w @automation-excellence/automex
HOST=127.0.0.1 PORT=4321 npm run start -w @automation-excellence/automex
```

Set `SITE_ORIGIN` in the build environment to override the default canonical origin for a staging build. Supply `BACKEND_API_ORIGIN` and `BACKEND_API_TOKEN` in the runtime environment or app-local `.env`. The build can run without either API value. Automex redirects to `/en/`, and Infinity redirects to `/prs/` with `/ps/` and `/en/` also available. The layout reads published content and site settings at runtime. A local database needs published pages for the navigation and language links to appear.

For the existing private staging listener, set `BACKEND_API_ORIGIN=https://api.automex.tech` and `BACKEND_API_SOCKET` to the absolute path of the accessible API socket. Start Node with `NODE_EXTRA_CA_CERTS` set to the operator-provided API certificate when the certificate is outside the system trust store. Set it in the process environment so Node loads it on startup. The private socket and matching frontend token are required to use that listener. [Staging runbook](../operations/RUNBOOK.md#automex-vps-staging-instance) · [API integration guide](../packages/api-contract/FRONTEND-INTEGRATION.md)

`BACKEND_API_TIMEOUT_MS` defaults to `5000`. For a slower development connection, set it in the local app's environment, for example `25000` for the private staging API over SSH. Use an integer from `1` through `60000`.
