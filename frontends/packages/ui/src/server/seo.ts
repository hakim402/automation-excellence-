import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { publishedLanguages } from "../site/languages";
import { scopedPath, supportedLocale } from "../site/paths";
import type { SiteConfig } from "../site/types";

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
    const stylesheet = config.sitemapStylesheet
      ? `<?xml-stylesheet type="text/css" href="${xml(config.sitemapStylesheet)}"?>\n`
      : "";
    return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n${stylesheet}<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${urls.join("")}</urlset>\n`, { headers: { ...headers, "Cache-Control": "public, max-age=0, s-maxage=20" } });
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
