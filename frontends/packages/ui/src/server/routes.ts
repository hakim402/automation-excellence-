import type { APIRoute, AstroGlobal } from "astro";
import { quoteOptions, submitQuote } from "../contact/inquiry-server";
import { previewHeaders, resolvePreview, servePreviewMedia } from "../site/preview";
import { resolveRoute, serveMedia } from "../site/routing";
import { serveRobots, serveSitemap } from "../site/seo";
import type { SiteConfig } from "../site/types";
import { getBackend } from "./backend";

type PageContext = Pick<AstroGlobal, "params" | "url" | "response" | "session">;

export async function loadPublishedPage(context: PageContext, config: SiteConfig) {
  const { params, url, response } = context;
  const route = await resolveRoute(config, params.locale, url, getBackend);
  if (route instanceof Response) return route;

  response.status = route.status;
  response.headers.set("Cache-Control", "no-store");
  if (route.status === 503) response.headers.set("Retry-After", "60");
  return route;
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
