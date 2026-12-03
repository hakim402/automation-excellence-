import type { APIRoute } from "astro";
import { submitQuote } from "@automation-excellence/ui/inquiry-server";
import { siteConfig } from "../../../i18n/locales";
import { getBackend } from "../../../server/api";

export const POST: APIRoute = ({ request, params, site, url, clientAddress }) =>
  submitQuote(request, params.locale, siteConfig, getBackend, import.meta.env.DEV ? url.origin : site!.origin, clientAddress);
