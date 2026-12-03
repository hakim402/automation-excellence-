import type { SiteConfig } from "@automation-excellence/ui/site-types";
import logo from "../../../../packages/ui/src/assets/brands/automex/assets/logo-header.webp";
import socialPreview from "../../../../packages/ui/src/assets/brands/automex/assets/social-preview.jpg";
import en from "./messages/en.json";

export const siteConfig: SiteConfig = {
  brand: "automex",
  name: "Automex",
  defaultLocale: "en",
  labels: { en },
  logo: logo.src,
  socialPreview: socialPreview.src,
};
