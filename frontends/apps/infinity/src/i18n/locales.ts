import type { DetailMessages, SiteConfig } from "@automation-excellence/ui/site-types";
import type { Locale } from "@automation-excellence/api-contract/content";
import logo from "../../../../packages/ui/src/assets/brands/infinity/assets/logo-header.webp";
import socialPreview from "../../../../packages/ui/src/assets/brands/infinity/assets/social-preview.jpg";
import en from "./messages/en.json";
import prs from "./messages/prs.json";
import ps from "./messages/ps.json";

export const messages = { en, prs, ps } satisfies Record<Locale, DetailMessages>;

export const siteConfig: SiteConfig = {
  brand: "infinity",
  name: "Infinity",
  defaultLocale: "prs",
  labels: messages,
  logo: logo.src,
  socialPreview: socialPreview.src,
};
