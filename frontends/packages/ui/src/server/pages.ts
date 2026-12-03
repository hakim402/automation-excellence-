import type { Locale } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { scopedPath, supportedLocale } from "../site/paths";
import type { ContentRoute, SiteConfig } from "../site/types";

type GetBackend = () => ReturnType<typeof createBackendClient>;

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
