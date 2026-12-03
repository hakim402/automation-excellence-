# Frontend integration with the Automex and Infinity API v1

Use this reference to build the two Astro sites against the shared Django and Wagtail backend. The [TypeScript types](src/) describe the wire shapes, and the [JSON fixtures](fixtures/) support UI development before a CMS has published content. This guide covers the implemented API and the Astro routes and behavior to build around it. Track frontend implementation and staging acceptance in the [frontend v1 plan](../../plans/frontend/v1-development.md).

## 1. Connect from each Astro server

| Public site | Credential configured in Django | Local Astro origin | Locales and direction | Root redirect |
|---|---|---|---|---|
| `https://automex.tech` | `FRONTEND_AUTOMEX_TOKEN` | `http://127.0.0.1:4321` | `en` English, LTR | `/en/` |
| `https://infinity-solutions.pro` | `FRONTEND_INFINITY_TOKEN` | `http://127.0.0.1:4322` | `prs` Dari, RTL. `ps` Pashto, RTL. `en` English, LTR. | `/prs/` |

- Run Django locally with the [backend setup guide](../../backend/README.md#local-setup). The local API origin is `http://127.0.0.1:8000`. For hosted environments, get the certificate-verified private API origin and the site's credential through the deployment configuration. The public Wagtail admin host serves the admin UI and admin static files. The private listener serves the API and probes. [Deployment runbook](../../operations/RUNBOOK.md#provision-staging)
- Give each Astro app its own server-only API origin and matching bearer credential. The examples call these variables `BACKEND_API_ORIGIN` and `BACKEND_API_TOKEN`. Keep them out of `PUBLIC_*` variables, browser bundles, rendered HTML, and logs. Django derives the brand from the bearer credential. Supply the locale explicitly on every request, and derive it from the validated frontend route or preview context. [Brand registry](../../backend/brands/registry.py) · [Authentication and locale checks](../../backend/api/v1/scope.py)
- Configure the public canonical origin separately from the private API origin. Render CMS pages on demand for publication and unpublication to take effect without a rebuild. Preserve the API's `Cache-Control: no-store` on redirects, errors, and media. Apply `no-store` to preview and inquiry responses as well. Keep static frontend assets cacheable under the frontend's own policy. [Project structure](../../tech-stack/PROJECT-STRUCTURE.md#frontend-pages-and-routes)
- The local bootstrap creates brand and locale trees. Publish representative pages and media in Wagtail for live integration. Fixtures use synthetic paths, media references, capability references, and preview grants. Use returned references when making live requests. [Fixture guide](README.md)

Both apps use the server-only `@automation-excellence/api-contract/server` entry point for typed `getPage` and `getSite` calls and authorized public media. The app supplies its own runtime origin, token, and optional private Unix socket. See the [frontend setup](../../apps/README.md) for workspace commands and the staging connection settings.

Run this from a development environment where the local origin and selected brand token are already set as server-only environment variables. For example, use the Infinity token and set the locale to `prs` to check Dari settings.

```sh
curl --fail-with-body --silent --show-error --get \
  --header "Authorization: Bearer ${BACKEND_API_TOKEN:?}" \
  --data-urlencode "locale=prs" \
  "${BACKEND_API_ORIGIN:?}/api/v1/site/"
```

Use one server-side client for JSON requests, with a bounded timeout and explicit status handling. This example shows a page lookup. Handle its status and JSON result using Sections 3 and 8.

```ts
const url = new URL("/api/v1/page/", apiOrigin);
url.search = new URLSearchParams({ locale, path: canonicalPath }).toString();

const response = await fetch(url, {
  headers: { Authorization: `Bearer ${apiToken}`, Accept: "application/json" },
  cache: "no-store",
  redirect: "manual",
  signal: AbortSignal.timeout(5_000),
});
```

## 2. Endpoint reference

All paths below are on the private backend origin and include the trailing slash. JSON POST requests require `Content-Type: application/json` and the bearer header. Media is a binary response on success. [Django URL definitions](../../backend/api/v1/urls.py)

| Method and path | Request | Success |
|---|---|---|
| `GET /api/v1/page/` | Query `locale`, `path` | `200` with `{ "kind": "page", "page": Page }` or `{ "kind": "redirect", "to": Path }` |
| `GET /api/v1/site/` | Query `locale` | `200` with `Site` |
| `GET /api/v1/sitemap/` | Query `locale` | `200` with `{ "entries": [{ "path": Path, "alternates": Alternate[] }] }` |
| `GET /api/v1/media/<reference>/` | Query `locale`, optional request `Range`, and `X-Preview-Grant` only for draft assets | `200` binary, or `206` for a valid supported range |
| `HEAD /api/v1/media/<reference>/` | Same scope and optional headers as GET | `200` or `206` headers with an empty body |
| `POST /api/v1/preview/` | JSON `{ "locale": Locale, "grant": string }`, up to 4,096 bytes | `200` with `{ "page": Page, "site": Site }` |
| `POST /api/v1/inquiries/` | Quote JSON from Section 7, up to 16,384 bytes | `201` created or `200` identical retry, both with `{ "status": "received" }` |

Operators can check `GET /healthz/` for Django liveness and `GET /readyz/` for database readiness on the local or private listener. Readiness returns `200` with `{"status":"ready"}` or `503` with `{"status":"unavailable"}`. These routes are operational probes. [Probe implementation](../../backend/config/views.py)

## 3. Resolve and render pages

### Public paths and HTTP status

Request a root-relative path with the matching locale prefix and trailing slash, for example `/ps/services/digital-marketing/seo/`. Pass only the pathname, with no origin, query string, or fragment. Use `URLSearchParams` to encode the query with Unicode slugs. Django accepts slash-delimited word and hyphen segments and limits decoded paths to 2,000 UTF-8 bytes. Reject malformed or unsupported public routes at the frontend as a localized 404. Use returned paths for internal links and quote source values. [Path validation](../../backend/content/routes.py)

| Page lookup result | Astro response |
|---|---|
| `200`, `kind: "page"` | Render the page variant at the returned canonical path. |
| `200`, `kind: "redirect"` | Return a real HTTP `301` with `Location` set to the validated same-domain `to` path. Retain `no-store`. |
| `404 not_found` | Render a localized 404 with links back to the current locale's Home or Services. |
| Upstream timeout or temporary failure | Render a localized 503 and log diagnostics server-side. Use 500 for unexpected frontend failures. |

Backend aliases resolve directly to the current live canonical path, including after multiple slug changes. If the target or required parent is unpublished, the old and current URLs return 404. Keep a public catch-all or equivalent fallback that can send legacy paths to the API, including paths that no longer match a current dynamic page. [Redirect fixture](fixtures/automex-redirect.json) · [Missing translation fixture](fixtures/missing-translation.json)

Use the published Services and Work page payloads as their respective indexes. Use the sitemap for the full set of public paths. The v1 API has no separate search, generic CMS collection, or pagination endpoint. Editors manage and publish records in Wagtail.

### Page envelope and content variants

All page variants include `type`, `locale`, `path`, `title`, `seo`, `alternates`, and `content`. Use `type` as the render discriminator. `seo.title` and `seo.description` are nullable. Each `Alternate` contains `locale` and `path`. An absent optional object is `null`. Lists can be empty, and editable text can be an empty string. Use the order from the response for editorial lists.

| `type` | Typical localized route | `content` and rendering |
|---|---|---|
| `home` | `/{locale}/` | `hero`, `services`, `featuredWork`, `contact`. Each has `heading`, `summary`, `action: Link \| null`, and `media: Media \| null`. `services.items` holds service cards, and `featuredWork.items` holds case study cards. Hide Featured Work when its list is empty. [Example](fixtures/automex-en-home.json) |
| `services` | `/{locale}/services/` | `bodyHtml` and ordered `items: ServiceCard[]`. The Home service list follows this directory order. [Example](fixtures/automex-en-services.json) |
| `service` | `/{locale}/services/{slug}/` | `serviceKey`, `goal`, `bodyHtml`, nullable `heroMedia`, nullable `featuredVideo`, and ordered `capabilities: CapabilityCard[]`. Offer a quote CTA. Link to each capability and use `hasDemo` to decide whether it gets a gallery link. [Example](fixtures/automex-en-service.json) |
| `capability` | `/{locale}/services/{serviceSlug}/{capabilitySlug}/` | `serviceKey`, `capabilityRef`, `summary`, `bodyHtml`, nullable `heroMedia`, and `demos`. Each demo has `caption`, nullable `description`, and ordered `media: Media[]`. Hide the gallery if empty and retain the quote CTA. [Pashto example](fixtures/infinity-ps-capability.json) |
| `work` | `/{locale}/work/` | `bodyHtml` and `items: CaseStudyCard[]`. This route, references to it in navigation, and the Home Featured Work items follow the live case studies in the current locale. [Example](fixtures/automex-en-work.json) |
| `caseStudy` | `/{locale}/work/{slug}/` | `summary`, `bodyHtml`, `relatedServices: ServiceCard[]`, and `media: Media[]`. The published cover, when available, is first, followed by the published gallery assets in editorial order. Keep demo labels present in the returned title or media caption. [Example](fixtures/automex-en-caseStudy.json) |
| `about` | `/{locale}/about/` | `bodyHtml`. [Example](fixtures/automex-en-about.json) |
| `contact` | `/{locale}/contact/` | `bodyHtml`. Render approved contact details from site settings and implement the quote form in Astro. [Example](fixtures/automex-en-contact.json) |
| `privacy` | `/{locale}/privacy/` | `bodyHtml`. Use the current locale's published privacy content. [Example](fixtures/automex-en-privacy.json) |

Case study cards on Home and Work carry `supportingImages`. The backend supplies a pair of scoped gallery image placements in gallery order when it finds two distinct files besides the cover. An empty list means the pair is unavailable. The frontend also accepts older responses that omit the field. IntelliCart and Job Prep use their illustration pair when published supporting images are unavailable.

Case study details use the scoped `media` list for the gallery and video player. Images keep their editorial order, with thumbnail navigation when the list has more than one image. Videos retain their captions and use deferred playback. The detail page gets its quote section from the same locale’s published Home page.

| Reusable object | Fields |
|---|---|
| `Link` | `label`, `path` |
| `ServiceCard` | `serviceKey`, `title`, `path`, `summary` |
| `CapabilityCard` | `capabilityRef`, `title`, `path`, `summary`, `hasDemo`, sanitized `bodyHtml`, nullable `previewMedia` |
| `CaseStudyCard` | `title`, `path`, `summary`, `cover: Media \| null` |

Render only backend-sanitized `bodyHtml` as HTML. Render headings, labels, summaries, descriptions, and captions as escaped text. Published data is scoped to the bearer brand and current locale, and depends on the live state of required ancestors. A draft can coexist with a previously published revision. [Serializers and HTML sanitization](../../backend/api/v1/content.py) · [Page types](src/content.ts)

Service keys are stable data keys. Service URLs and capability URLs come from published paths. Use the opaque `capabilityRef` from the API for preselection.

The service hero uses the first image or video in the selected hero example, then the existing featured video. A capability follows the same hero rule and falls back to its first approved gallery asset. Its parent section uses the first asset in the dedicated parent-service placement, then its first gallery asset, then its dedicated hero asset. Each value is `null` when no approved media is available. Render a branded fallback for a service hero with no media and omit inline media when absent. Capability sections embed the live child revision's sanitized `bodyHtml`, even in a service draft preview. Each capability keeps its full gallery on its detail endpoint. Existing consumers can continue reading `featuredVideo`, `hasDemo`, and `demos`.

The shared Astro detail template links each capability title to its published path. A capability with `hasDemo: true` also gets a work link to `#work-examples` on that path. The destination renders that section only when its current response contains demo media. Service and capability quote links carry the [preselection query](#preselect-a-service-or-capability) to Contact.

| Key | Service |
|---|---|
| `web` | Website & Web Services |
| `software` | Software Development |
| `mobile` | Mobile App Development |
| `ai-automation` | AI & Automation |
| `digital-marketing` | Digital Marketing & SEO |
| `cybersecurity` | Cybersecurity |

## 4. Settings, localization, and SEO

`GET /api/v1/site/?locale=prs` returns `locale`, `direction`, `siteName`, nullable `publicEmail`, nullable `publicPhone`, nullable `logo` in the image media shape, `headerLinks`, `footerLinks`, and `seoDefaults`. Links contain `label` and `path`. SEO defaults have nullable `title` and `description`. Brand identity and contacts are shared across that brand's locales. Navigation and SEO defaults come from the published settings for the selected locale. If there is no published settings revision, the API supplies the brand name, empty link arrays, and nulls for missing optional values. [Site types](src/site.ts) · [Dari site fixture](fixtures/infinity-prs-site.json)

- Set `<html lang>` from the current locale code and `dir` from the matching direction. Use frontend message files for static buttons, form labels, errors, and status messages. Use the brand font and layout references and check mixed-direction text in Dari and Pashto. [Brand guides](../../brand-kit/BRAND-GUIDELINES.md)
- Build Infinity's language switcher using the current page's `alternates`. Each entry points to an actual published translation. Preserve its exact path. Omit unavailable translations and treat Automex as English only.
- Compute canonical URLs on the configured public domain from `page.path`. Prefer each non-null page SEO value over its locale default, then use a title fallback such as `page.title`. Use published alternate paths for `hreflang` and a self-reference on localized pages. Add branded social imagery as appropriate. Keep aliases and preview URLs out of canonical and indexing signals.
- Fetch `GET /api/v1/sitemap/?locale=…` once per enabled locale and assemble that site's `/sitemap.xml` from `entries[].path` and `alternates`. Use absolute URLs on the public domain and escape XML. The payload contains current published canonical paths. If an enabled locale cannot be loaded due to a temporary upstream failure, return a 503 so crawlers can retry. Keep preview routes out of XML and use `noindex` on preview responses. [Sitemap fixture](fixtures/infinity-ps-sitemap.json)

## 5. Deliver images, video, posters, and captions

The Home layout uses the same-domain media route for the published site logo, section media, and case-study covers. The Home hero uses the checked-in brand artwork when the published response has no hero media. FE-05 uses the public media route on service and capability pages. FE-09 connects private draft media.

`Media` contains `kind: "image" | "video"`, `url`, `alt: string | null`, `caption: string | null`, nullable integer `width` and `height`, nullable `posterUrl`, and `tracks` with `url`, `locale`, and `label`. These URLs have the form `/media/<opaque-reference>/` on the public site. Reference values are tied to the placement, brand, and locale. Poster and caption references have the same delivery contract as the main asset. [Media shape](src/content.ts) · [Delivery implementation](../../backend/api/v1/media.py)

1. Render a same-domain URL for each asset that carries the **owning content locale**. A simple convention is `/media/<reference>/?locale=ps`. Add it to the logo, each image or video, posters, and caption tracks. A track's `locale` is its caption language for `srclang`. Use the enclosing page or site locale for delivery even if the track has a different language.
2. In the Astro media route, validate the locale and the single opaque path segment, then call `GET` or `HEAD /api/v1/media/<reference>/?locale=<owning-locale>` with the app's bearer credential. Copy the browser's `Range` when present. Use trusted server session state for draft media, as described in Section 6.
3. Stream the body back and preserve the status and available `Content-Type`, `Content-Length`, `Content-Range`, `Accept-Ranges`, `Cache-Control`, and `X-Content-Type-Options`. A HEAD response has no body. Preserve `206` and `416`; a local invalid or unsatisfiable range returns `416` and `Content-Range: bytes */<total>`. The backend serves single ranges locally and delegates hosted delivery to private Nginx. Filter upstream headers and keep internal acceleration paths private. [Byte-range fixture](fixtures/automex-video-range.json)
4. For an image, use its dimensions when present and use `alt=""` if the backend returns null for decorative media. Render MP4 with native controls, `playsinline`, a poster when present, and WebVTT tracks. Use browser video seeking to test the proxy. The response's content type is authoritative, since file references carry no extension.

Published media can be revoked when its placement, ancestor page, or demo is unpublished. A reference for a different locale or brand returns 404. After an edit changes a reference, use the one returned with the new page response. [Media publication and lookup](../../backend/content/media.py)

## 6. Integrate Wagtail draft preview

1. Provide a server-rendered `/preview/` route on each frontend. Wagtail opens `/preview/?locale=<locale>&grant=<grant>` on the configured frontend origin. Set `FRONTEND_AUTOMEX_PREVIEW_ORIGIN` and `FRONTEND_INFINITY_PREVIEW_ORIGIN` in the backend to the corresponding app origins. Staging needs explicit origins. Use HTTPS for hosted preview. [Wagtail handoff](../../backend/content/admin_previews.py)
2. Exchange the handoff on the Astro server via `POST /api/v1/preview/` with `{ "locale": "<locale>", "grant": "<grant>" }` and the app's bearer header. A successful exchange returns the pinned page and scoped site settings in `{ page, site }`; use the same renderers as the public routes. Wagtail issues grants for page, demo-placement, or public settings revisions. Draft context is separate from the live route. [Preview fixture](fixtures/infinity-ps-preview.json)
3. Store the grant and locale in a short-lived server-side preview session. After exchange, redirect to a clean same-origin preview URL. A browser session cookie should contain only an opaque session ID, use `HttpOnly`, `SameSite=Lax`, and `Secure` on HTTPS, and apply to the preview route and its media requests. Backend grants expire after five minutes. Avoid logging the query string and set `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, and `X-Robots-Tag: noindex, nofollow` on the handoff and rendered preview.
4. Route draft media through a preview-aware media URL. Read the grant from the server session and send it in `X-Preview-Grant` to Django. Mark draft media URLs separately in the frontend, for example under `/preview/media/`, so public assets continue to use the public media route without a grant. Keep the token out of links, markup, scripts, and browser media URLs. A pasted draft media URL in a public session should fail. [Draft media fixture](fixtures/infinity-ps-draft-media.json) · [Public request without a grant](fixtures/draft-media-without-preview.json)
5. A malformed exchange or one that omits the `grant` key returns 400. An invalid, expired, wrong-brand, or wrong-locale grant returns 403. A draft media reference requested through the public endpoint without the grant returns 404. Display a localized expired or unavailable state with a way to generate a new preview in Wagtail. Keep preview failures separate from live rendering.

## 7. Create and submit localized inquiries

### Preselect a service or capability

Link from a service or capability to `/{locale}/contact/` with `service`, optional `capability`, and `from` query parameters. Build the query with `URLSearchParams` from the current page's `serviceKey`, `capabilityRef` if present, and `path`. For example, a fixture-based Pashto CTA could point to:

```text
/ps/contact/?service=digital-marketing&capability=cap-seo&from=%2Fps%2Fservices%2Fdigital-marketing%2Fseo%2F
```

The preselection query belongs to Astro. Resolve choices using the same locale's live Services directory and the selected service's capability list. Verify `from` against a live canonical page. If a choice or source is stale, show a localized message, clear invalid selections, and allow reselection or use the canonical Contact page as the source. A direct Contact visit starts with null service and capability and uses the Contact path. Keep the form usable when no optional service is selected.

### Submit from a same-origin form

Post the browser form to the site's same-origin Astro endpoint, for example `/{locale}/contact/submit/`. Check the browser origin against the site's configured origin or use equivalent CSRF protection. Apply abuse protection at the site boundary and validate cheaply before the Astro server forwards JSON to Django. Preserve submitted values on recoverable validation errors, associate messages with their fields, and announce submission status. [Inquiry types](src/inquiries.ts) · [Backend validation](../../backend/inquiries/forms.py)

| JSON field | Requirement |
|---|---|
| `locale` | Required. Match the frontend route locale and the brand. |
| `submissionId` | Required canonical hyphenated UUID. Generate a random UUID per new submission intent, for example via `crypto.randomUUID()`. |
| `name`, `email` | Required. Up to 120 and 254 characters respectively. Django validates the email and normalizes it to lowercase. |
| `company`, `phone` | Optional string or null. Up to 160 and 60 characters respectively. |
| `description` | Required multiline string. Up to 6,000 characters. |
| `location` | Required object. Automex takes `{ "countryCode": "GB" }` with a valid ISO 3166-1 alpha-2 code. Infinity takes `{ "province": "…", "city": null }` or a city with an optional province. At least one is required, and each is limited to 100 characters. |
| `sourcePath` | Required live canonical path for the same brand and locale. |
| `serviceKey` | Live service key in the current brand and locale, or null. |
| `capabilityRef` | Live stable capability reference under the selected service, or null. Up to 80 characters. |

Send only these fields. The shared types send explicit nulls for optional empty inputs. The backend normalizes text to NFC and trims surrounding whitespace. The total JSON byte limit also applies, including to multibyte Dari and Pashto input. Both sites use the same POST route.

```json
{
  "locale": "ps",
  "submissionId": "d6849dda-2b62-43fa-8c21-f5e02fdce693",
  "name": "Sample Visitor",
  "email": "visitor@example.test",
  "company": null,
  "phone": null,
  "description": "د لټون یو بېلګه‌ییز راپور.",
  "location": { "province": null, "city": "کابل" },
  "sourcePath": "/ps/services/digital-marketing/seo/",
  "serviceKey": "digital-marketing",
  "capabilityRef": "cap-seo"
}
```

Use the [Automex payload example](fixtures/automex-en-inquiry.json) for the country selector and the [Pashto payload example](fixtures/infinity-ps-inquiry.json) for province or city.

### Recognize success, manage retries, and localize validation

- `201` creates one inquiry and one notification job. An identical normalized retry with the same brand and UUID within 24 hours returns `200`, without duplicating the inquiry or job. Both return `{"status":"received"}`. Show the same confirmation. Notification delivery happens asynchronously. [Identical retry fixture](fixtures/infinity-ps-identical-retry.json) · [Intake implementation](../../backend/inquiries/intake.py)
- Keep the original UUID **and payload** while retrying an ambiguous timeout or temporary failure. A changed accepted submission with the same ID returns `409 submission_conflict`. Keep the form values and let the visitor intentionally resubmit the changed form with a fresh ID. An accepted identical retry can succeed even if the source was unpublished after it was first received.
- For `422`, bind returned field codes to localized messages. Example: `{"code":"validation_failed","fields":{"location":"invalid_location","capabilityRef":"invalid_selection"}}`. Use `invalid_source` or `invalid_selection` to ask the visitor to recheck a stale source or choice. Use the [validation fixture](fixtures/infinity-ps-inquiry-validation.json) and all [field error codes](src/errors.ts).
- For `429`, honor `Retry-After` in seconds and keep the pending attempt. The backend limits new accepted inquiries per brand per minute, currently 120 by default. Identical accepted retries bypass that window. [Throttling fixture](fixtures/infinity-ps-inquiry-throttle.json)
- Keep submitted personal information out of analytics, URLs, and server logs. Staff view and manage received inquiries in Wagtail. The frontend renders a confirmation and localized Privacy link.

## 8. Interpret errors and keep the client compatible

Django v1 JSON errors use `{ "code": string, "fields": { … } }`. Match on status and code. `fields` maps field names to code strings and is usually empty outside quote validation. Reverse proxies and framework-level failures can return non-JSON. Parse only when appropriate and catch network exceptions, timeouts, and malformed bodies. [Error types](src/errors.ts) · [Example errors](fixtures/)

| Status and code | Frontend handling |
|---|---|
| `400 invalid_request` | Check method, required query or JSON parameters, supported locale, body limit, and UUID. Treat malformed public paths as localized 404 at the route boundary. |
| `401 unauthorized` | A missing or invalid backend bearer is a server configuration error. Log the route and status without credentials or visitor data and show a generic localized error. |
| `403 forbidden` | A defined locale is outside the credential's brand or a preview grant is invalid. Keep unsupported public locales out of routing and show the appropriate unavailable state for draft preview. |
| `404 not_found` | Localized missing page for content or a missing or inaccessible asset response on the media route. |
| `409 submission_conflict` | Preserve inputs and guide the visitor through a deliberate resubmission with a new ID. |
| `416` | Binary media range response, with no JSON error envelope from local Django. Pass through status and content-range information. |
| `422 validation_failed` | Localize field errors in the form and preserve inputs. Codes are `required`, `invalid_email`, `invalid_location`, `invalid_selection`, `invalid_source`, `invalid_value`, and `too_long`. |
| `429 rate_limited` | Use `Retry-After`, keep form values, and provide a localized retry state. |
| `503 unavailable` or an upstream timeout | Serve localized 503 for page content and offer retry. Preserve the original inquiry attempt on transient failures. |

Read the shared [TypeScript contract](src/) from each app's server and integration code. Allow additive response fields and check the discriminators you render. Build both Astro apps against shared contract changes and deploy compatible backend changes first. Keep fields and internal paths that the UI does not use out of the browser-facing response or page properties.

## 9. Implement and verify in this order

| Frontend plan | Integration check |
|---|---|
| FE-01, FE-03 | Configure each app independently and smoke-test site and Home lookups for Automex English and Infinity Dari, Pashto, and English. Inspect browser requests and assets for credential or private origin exposure. Check RTL and language switching. |
| FE-04–FE-06 | Render all nine variants from fixtures, then verify real publishing, ordering, and unpublishing in Wagtail. Check Digital Marketing's featured video, SEO gallery, Video Marketing demo, and Work visibility when the first or last case study changes. Verify a missing translation and a capability without media. |
| FE-05 | Check image alt text, posters and captions, authorized media requests, HEAD, range seeking and 416, and revocation after unpublishing. Check separate locale and brand access. |
| FE-07 | Send an Automex country inquiry and a Pashto Infinity capability inquiry. Verify both in the right Wagtail inbox with the correct source. Exercise direct visits, stale preselection, field errors, duplicate retry, conflict, rate limit, and upstream timeout. |
| FE-08, FE-09 | Verify one-hop 301 and localized 404/503, canonical URLs, alternates and sitemap. Preview a draft and its media, keep live content unchanged, and reject expired or wrong-brand grants and draft media without a session. |
| FE-10, FE-11 | Build and release each app independently, then run desktop, phone, and RTL checks and rehearse rollback in staging. Use approved localized content and media for launch acceptance. |

Backend behavior is covered by the [contract fixture checks](../../backend/tests/test_contract.py), [live content tests](../../backend/tests/test_live_api.py), [media and preview tests](../../backend/tests/test_media.py), [inquiry tests](../../backend/tests/test_inquiries.py), and [launch rehearsal](../../backend/tests/test_launch_rehearsal.py). Frontend builds and the live cross-site acceptance checklist belong to the [frontend v1 plan](../../plans/frontend/v1-development.md).
