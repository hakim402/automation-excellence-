import type { APIContext } from "astro";
import type { Locale } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import type { Preview } from "@automation-excellence/api-contract/site";
import { scopedPath, supportedLocale } from "../site/paths";
import type { ContentRoute, SiteConfig } from "../site/types";
import { serveMedia } from "./media";
import { getHomeQuote } from "./pages";

type Backend = ReturnType<typeof createBackendClient>;
type Context = Pick<APIContext, "url" | "session">;
type Result = { route: ContentRoute } | { status: 400 | 403 | 503; locale: Locale } | Response;
const previewId = /^[a-f0-9]{32}$/;
const grantFormat = /^[A-Za-z0-9_-]{43}$/;
const sessionKey = (id: string) => `draft:${id}`;
const ttl = 300;
const useHomeQuote = new Set(["service", "capability", "services", "work", "caseStudy", "about"]);

export const previewHeaders = {
  "Cache-Control": "private, no-store",
  "X-Robots-Tag": "noindex, nofollow",
  "Referrer-Policy": "no-referrer",
};

function privateMediaUrls(data: Preview, id: string): Preview {
  // The preview payload is JSON. Only complete media references use the private proxy.
  return JSON.parse(JSON.stringify(data), (_key, value: unknown) =>
    typeof value === "string" && /^\/media\/[A-Za-z0-9_.-]{1,100}\/$/.test(value)
      ? `/preview/${id}${value}` : value);
}

async function fetchPreview(backend: Backend, locale: Locale, grant: string): Promise<Preview> {
  const result = await backend.getPreview({ locale, grant });
  if (result?.page?.locale !== locale || result.site?.locale !== locale || !scopedPath(result.page.path, locale)) {
    throw new BackendApiError(503);
  }
  return result;
}

export async function resolvePreview(config: SiteConfig, view: string | undefined, { session, url }: Context,
  backend: () => Backend): Promise<Result> {
  const parts = view?.split("/") ?? [];
  const id = parts[1];
  const requestedLocale = parts[0] ?? url.searchParams.get("locale") ?? undefined;
  const locale = supportedLocale(config, requestedLocale) ? requestedLocale : config.defaultLocale;
  if (!supportedLocale(config, requestedLocale)) return { locale, status: requestedLocale ? 403 : 400 };
  if (!session) return { locale, status: 503 };

  try {
    if (!view) {
      const grants = url.searchParams.getAll("grant");
      if (grants.length !== 1 || !grantFormat.test(grants[0])) return { locale, status: 400 };
      await fetchPreview(backend(), locale, grants[0]);
      const key = crypto.randomUUID().replaceAll("-", "");
      session.set(sessionKey(key), { locale, grant: grants[0] }, { ttl });
      return new Response(null, {
        status: 303,
        headers: { ...previewHeaders, Location: `/preview/${locale}/${key}/` },
      });
    }

    if (parts.length !== 2 || !previewId.test(id)) return { locale, status: 403 };
    const entry = await session.get<{ locale: Locale; grant: string }>(sessionKey(id));
    if (!entry || entry.locale !== locale) return { locale, status: 403 };
    const client = backend();
    const { page, site } = privateMediaUrls(await fetchPreview(client, locale, entry.grant), id);
    const directoryQuote = useHomeQuote.has(page.type) ? await getHomeQuote(client, locale) : undefined;
    return { route: { status: 200, page, site, locale, directoryQuote, preview: true } };
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
    if (error.status === 403 && id && previewId.test(id)) session.delete(sessionKey(id));
    return { locale, status: error.status === 403 ? 403 : 503 };
  }
}

export async function servePreviewMedia(config: SiteConfig, { request, params, session, url }: APIContext, backend: () => Backend) {
  const locale = url.searchParams.get("locale") ?? undefined;
  const id = params.id;
  const entry = id && previewId.test(id) ? await session?.get<{ locale: Locale; grant: string }>(sessionKey(id)) : undefined;
  if (!entry || !supportedLocale(config, locale) || entry.locale !== locale) {
    return new Response(null, { status: 404, headers: previewHeaders });
  }
  const media = await serveMedia(config, request, params.reference, request.method === "HEAD" ? "HEAD" : "GET", backend, entry.grant);
  for (const [name, value] of Object.entries(previewHeaders)) media.headers.set(name, value);
  return media;
}
