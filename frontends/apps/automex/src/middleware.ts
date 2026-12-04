import { defineMiddleware } from "astro:middleware";
import type { Path } from "@automation-excellence/api-contract/content";
import { redirectPublishedPage } from "@automation-excellence/ui/routes";
import { siteConfig } from "./brand/site";

const caseStudies = new Map<string, Path>([
  ["intellicart", "/en/work/intellicart/"],
  ["job-prep", "/en/work/job-prep/"],
  ["jahez-warehouse-system", "/en/work/jahez-warehouse-system/"],
  ["building-a-modern-digital-platform-for-global-trade-sourcing", "/en/work/jahez-trade-co/"],
]);

export const onRequest = defineMiddleware(async ({ request, url }, next) => {
  if (request.method !== "GET" && request.method !== "HEAD") return next();

  const legacy = url.pathname.match(/^\/(?:en\/)?case-studies(?:\/([a-z0-9-]+))?\/?$/u);
  if (!legacy) return next();

  const target = legacy[1] ? caseStudies.get(legacy[1]) : "/en/work/";
  if (!target) return next();

  return (await redirectPublishedPage(url, target, siteConfig)) ?? next();
});
