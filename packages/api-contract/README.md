# Shared API fixture contract

Start with the [frontend API integration guide](FRONTEND-INTEGRATION.md) for setup, endpoint and field reference, and Astro integration checks. Both frontend apps can read these JSON fixtures before they connect to Django. The TypeScript wire shapes are in [src](src/).

Each file describes one request and expected response. Its `brand` identifies the frontend credential to simulate. A brand is derived from a server-only bearer credential in a live request. Within the fixture, `request.path` contains the backend URL path and query string, while page paths, quote source paths, and media URLs in response bodies are relative to the public frontend domain. An explicit empty `Authorization` header simulates the missing-credential case.

| Examples | Cases |
|---|---|
| Published content | `automex-en-*` covers all page types. `infinity-prs-*`, `infinity-ps-*`, and `infinity-en-*` show locale and direction, alternates, settings, and sitemap. |
| Missing and redirects | `missing-translation`, `invalid-brand-locale`, `invalid-locale`, `automex-redirect`, and `upstream-unavailable`. |
| Media and preview | `automex-image`, `automex-video-range`, `infinity-ps-preview`, `infinity-ps-draft-media`, `draft-media-without-preview`, and `invalid-preview`. Binary fixture responses describe status and headers. Forward the draft grant through the private `X-Preview-Grant` header. |
| Quote requests | `automex-en-inquiry` and `infinity-ps-inquiry` show the two location shapes. The Pashto examples include identical retry, changed retry, field validation, and rate limiting. |

Treat fixtures as independent request examples except where an inquiry retry refers to an already accepted request with the same ID. Content and addresses are demonstration data. For errors and confirmation, map stable codes to localized interface messages. For a page redirect, use the same-domain path in `to` and return a 301. Keep drafts out of caches and keep credentials and preview grants on the server.
