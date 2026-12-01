import type { Page } from "@automation-excellence/api-contract/content";
import { scopedPath } from "../site/routing";

export type ServiceDetailPage = Extract<Page, { type: "service" | "capability" }>;

export function serviceParent(page: ServiceDetailPage) {
  const path = page.path.slice(0, page.path.lastIndexOf("/", page.path.length - 2) + 1);
  return scopedPath(path, page.locale) && path !== `/${page.locale}/` ? path : undefined;
}

export function serviceQuoteQuery(page: ServiceDetailPage) {
  const query = new URLSearchParams({ service: page.content.serviceKey });
  if (page.type === "capability") query.set("capability", page.content.capabilityRef);
  query.set("from", page.path);
  return query;
}
