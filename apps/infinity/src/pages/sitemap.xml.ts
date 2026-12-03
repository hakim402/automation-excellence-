import type { APIRoute } from "astro";
import { serveSitemap } from "@automation-excellence/ui/site-seo";
import { siteConfig } from "../i18n/locales";
import { getBackend } from "../server/api";

export const GET: APIRoute = ({ site }) => serveSitemap(site!, siteConfig, getBackend);
