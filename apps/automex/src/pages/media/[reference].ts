import type { APIRoute } from "astro";
import { serveImage } from "@automation-excellence/ui/site-routing";
import { siteConfig } from "../../i18n/locales";
import { getBackend } from "../../server/api";

export const GET: APIRoute = ({ params, url }) => serveImage(siteConfig, url, params.reference, "GET", getBackend);
export const HEAD: APIRoute = ({ params, url }) => serveImage(siteConfig, url, params.reference, "HEAD", getBackend);
