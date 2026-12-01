import type { APIRoute } from "astro";
import { serveMedia } from "@automation-excellence/ui/site-routing";
import { siteConfig } from "../../i18n/locales";
import { getBackend } from "../../server/api";

export const GET: APIRoute = ({ params, request }) => serveMedia(siteConfig, request, params.reference, "GET", getBackend);
export const HEAD: APIRoute = ({ params, request }) => serveMedia(siteConfig, request, params.reference, "HEAD", getBackend);
