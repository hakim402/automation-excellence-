import type { Alternate, Locale, Path } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { scopedPath, supportedLocale } from "./routing";
import type { SiteConfig } from "./types";

const language = { en: "en", prs: "fa-AF", ps: "ps-AF" } satisfies Record<Locale, string>;

export function publishedLanguages(config: SiteConfig, locale: Locale, path: Path, alternates: Alternate[]) {
  const paths = new Map([[locale, path]]);
  for (const alternate of alternates) {
    if (alternate.locale !== locale && supportedLocale(config, alternate.locale) && scopedPath(alternate.path, alternate.locale)) {
      paths.set(alternate.locale, alternate.path);
    }
  }
  return Array.from(paths, ([locale, path]) => ({ locale, path, language: language[locale] }));
}

const entities: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" };
const xml = (text: string) => text.replace(/[&<>"']/g, char => entities[char]);

export async function serveSitemap(site: URL, config: SiteConfig, getBackend: () => ReturnType<typeof createBackendClient>) {
  const headers = { "Cache-Control": "no-store", "Content-Type": "application/xml; charset=utf-8" };
  const locales = Object.keys(config.labels).filter(locale => supportedLocale(config, locale));
  try {
    const backend = getBackend();
    const maps = await Promise.all(locales.map(locale => backend.getSitemap(locale)));
    const entries = maps.flatMap((map, index) => {
      const locale = locales[index];
      return map.entries.flatMap(entry => scopedPath(entry.path, locale) ? [{ ...entry, locale }] : []);
    });
    const paths = new Set(entries.map(entry => entry.path));
    const urls = entries.map(({ path, locale, alternates }) => {
      const links = publishedLanguages(config, locale, path, alternates).filter(alternate => paths.has(alternate.path));
      const languages = links.length > 1 ? links.map(alternate =>
        `    <xhtml:link rel="alternate" hreflang="${alternate.language}" href="${xml(new URL(alternate.path, site).href)}" />\n`,
      ).join("") : "";
      return `  <url>\n    <loc>${xml(new URL(path, site).href)}</loc>\n${languages}  </url>\n`;
    });
    return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${urls.join("")}</urlset>\n`, { headers });
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
    return new Response(null, { status: 503, headers: { ...headers, "Retry-After": "60" } });
  }
}

export function serveRobots(site: URL) {
  return new Response(`User-agent: *\nAllow: /\nSitemap: ${new URL("/sitemap.xml", site).href}\n`, {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
