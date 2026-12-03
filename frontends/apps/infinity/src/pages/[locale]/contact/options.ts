import type { APIRoute } from "astro";
import { quoteOptions } from "@automation-excellence/ui/inquiry-server";
import { siteConfig } from "../../../i18n/locales";
import { getBackend } from "../../../server/api";

export const GET: APIRoute = ({ request, params }) =>
  quoteOptions(request, params.locale, siteConfig, getBackend);
