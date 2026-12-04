import type { APIRoute, AstroGlobal } from "astro";
import type { Path } from "@automation-excellence/api-contract/content";
import type { SiteConfig } from "../site/types";
import { getBackend } from "./backend";
import { quoteOptions, submitQuote } from "./inquiries";
import { serveMedia } from "./media";
import { resolveRoute } from "./pages";
import { previewHeaders, resolvePreview, servePreviewMedia } from "./preview";
import { serveRobots, serveSitemap } from "./seo";

type PageContext = Pick<AstroGlobal, "params" | "url" | "response" | "session">;

export async function loadPublishedPage(context: PageContext, config: SiteConfig) {
  const { params, url, response } = context;
  const route = await resolveRoute(config, params.locale, url, getBackend);
  if (route instanceof Response) return route;

  response.status = route.status;
  response.headers.set("Cache-Control", route.status === 200 && route.page?.type !== "contact" && !url.search
    ? "public, max-age=0, s-maxage=20"
    : "no-store");
  if (route.status === 503) response.headers.set("Retry-After", "60");
  return route;
}

export async function redirectPublishedPage(url: URL, target: Path, config: SiteConfig) {
  const destination = new URL(url);
  destination.pathname = target;
  const route = await resolveRoute(config, config.defaultLocale, destination, getBackend);
  if (route instanceof Response) return route;
  if (route.status !== 200) return;

  return new Response(null, {
    status: 301,
    headers: { Location: destination.pathname + destination.search, "Cache-Control": "no-store" },
  });
}

export async function loadPreviewPage(context: PageContext, config: SiteConfig) {
  const preview = await resolvePreview(config, context.params.view, context, getBackend);
  if (preview instanceof Response) return preview;

  for (const [name, value] of Object.entries(previewHeaders)) {
    context.response.headers.set(name, value);
  }
  if ("status" in preview) context.response.status = preview.status;
  return preview;
}

export const robots: APIRoute = ({ site }) => serveRobots(site!);

export function siteEndpoints(config: SiteConfig) {
  return {
    quoteOptions: ({ request, params }) => quoteOptions(request, params.locale, config, getBackend),
    submitQuote: ({ request, params, site, url, clientAddress }) =>
      submitQuote(request, params.locale, config, getBackend, import.meta.env.DEV ? url.origin : site!.origin, clientAddress),
    sitemap: ({ site }) => serveSitemap(site!, config, getBackend),
    getMedia: ({ params, request }) => serveMedia(config, request, params.reference, "GET", getBackend),
    headMedia: ({ params, request }) => serveMedia(config, request, params.reference, "HEAD", getBackend),
    previewMedia: context => servePreviewMedia(config, context, getBackend),
  } satisfies Record<string, APIRoute>;
}
