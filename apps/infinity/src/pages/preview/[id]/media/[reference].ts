import type { APIRoute } from "astro";
import { servePreviewMedia } from "@automation-excellence/ui/site-preview";
import { siteConfig } from "../../../../i18n/locales";
import { getBackend } from "../../../../server/api";

export const GET: APIRoute = context => servePreviewMedia(siteConfig, context, getBackend);
export const HEAD = GET;
