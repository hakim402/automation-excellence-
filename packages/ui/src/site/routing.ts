import type { Locale, Path } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import type { ContentRoute, SiteConfig } from "./types";

type GetBackend = () => ReturnType<typeof createBackendClient>;
const publicPath = /^\/(?:[\p{L}\p{N}_-]+\/)+$/u;
const mediaReference = /^[A-Za-z0-9_.-]{1,100}$/;
const mediaTypes = new Set(["image/png", "image/jpeg", "image/webp", "video/mp4", "text/vtt"]);
const deliveryHeaders = ["Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"];

export function supportedLocale(config: SiteConfig, locale: string | undefined): locale is Locale {
  return locale !== undefined && Object.hasOwn(config.labels, locale);
}

export function scopedPath(path: unknown, locale: Locale): path is Path {
  return typeof path === "string" && path.startsWith(`/${locale}/`) && publicPath.test(path) && new TextEncoder().encode(path).length <= 2000;
}

function requestedPath(raw: string, locale: Locale) {
  if (raw.length > 6000 || /%2f/i.test(raw)) return undefined;
  try {
    const decoded = decodeURIComponent(raw);
    const path = decoded.endsWith("/") ? decoded : `${decoded}/`;
    return scopedPath(path, locale) ? path : undefined;
  } catch {
    return undefined;
  }
}

export async function getHomeQuote(backend: ReturnType<GetBackend>, locale: Locale) {
  const homePath = `/${locale}/` as const;
  try {
    const result = await backend.getPage(locale, homePath);
    if (result?.kind === "page" && result.page?.type === "home" &&
        result.page.locale === locale && result.page.path === homePath) {
      return result.page.content.contact;
    }
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
  }
}

export async function resolveRoute(config: SiteConfig, localeParam: string | undefined, url: URL, getBackend: GetBackend): Promise<ContentRoute | Response> {
  if (!supportedLocale(config, localeParam)) return { status: 404, locale: config.defaultLocale };
  const locale = localeParam;
  const path = requestedPath(url.pathname, locale);
  if (!path) return { status: 404, locale };

  try {
    const backend = getBackend();
    const [settings, content] = await Promise.allSettled([backend.getSite(locale), backend.getPage(locale, path)]);
    if (settings.status === "rejected" && !(settings.reason instanceof BackendApiError)) throw settings.reason;
    const site = settings.status === "fulfilled" && settings.value?.locale === locale ? settings.value : undefined;

    if (content.status === "rejected") {
      if (!(content.reason instanceof BackendApiError)) throw content.reason;
      return { status: content.reason.status === 404 ? 404 : 503, locale, site };
    }
    const result = content.value;
    const canonical = result?.kind === "redirect" ? result.to
      : result?.kind === "page" && result.page.locale === locale ? result.page.path : undefined;
    if (scopedPath(canonical, locale) && (result?.kind === "redirect" || !url.pathname.endsWith("/"))) {
      const target = new URL(canonical, url);
      return new Response(null, { status: 301, headers: { Location: target.pathname + url.search, "Cache-Control": "no-store" } });
    }
    if (site && result?.kind === "page" && result.page?.locale === locale && scopedPath(result.page.path, locale)) {
      const { page } = result;
      const directoryQuote = (page.type === "services" || page.type === "work" || page.type === "caseStudy" || page.type === "about") ? await getHomeQuote(backend, locale) : undefined;
      return { status: 200, locale, site, page, directoryQuote };
    }
    return { status: 503, locale };
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
    return { status: 503, locale };
  }
}

export function scopedMediaUrl(path: string | null | undefined, locale: Locale) {
  const reference = path?.match(/^\/(?:preview\/[a-f0-9]{32}\/)?media\/([A-Za-z0-9_.-]{1,100})\/$/)?.[1];
  return reference && reference !== "." && reference !== ".." ? `${path}?locale=${locale}` : undefined;
}

export async function serveMedia(config: SiteConfig, request: Request, reference: string | undefined, method: "GET" | "HEAD", getBackend: GetBackend, previewGrant?: string) {
  const locale = new URL(request.url).searchParams.get("locale") ?? undefined;
  const headers = new Headers({ "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" });
  if (!supportedLocale(config, locale) || !reference || !mediaReference.test(reference) || reference === "." || reference === "..") {
    return new Response(null, { status: 404, headers });
  }

  try {
    const upstream = await getBackend().getMedia(locale, reference, method, request.headers.get("Range") ?? undefined, previewGrant);
    const type = upstream.headers.get("Content-Type")?.split(";", 1)[0] ?? "";
    if (upstream.status === 416) {
      await upstream.body?.cancel();
      const contentRange = upstream.headers.get("Content-Range");
      if (contentRange) headers.set("Content-Range", contentRange);
      return new Response(null, { status: 416, headers });
    }
    if (!mediaTypes.has(type)) {
      await upstream.body?.cancel();
      return new Response(null, { status: 404, headers });
    }
    for (const name of deliveryHeaders) {
      const value = upstream.headers.get(name);
      if (value && (name !== "Content-Length" || !upstream.headers.has("Content-Encoding"))) headers.set(name, value);
    }
    return new Response(method === "GET" ? upstream.body : null, { status: upstream.status, headers });
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
    return new Response(null, { status: error.status === 404 || (previewGrant && error.status === 403) ? 404 : 503, headers });
  }
}
