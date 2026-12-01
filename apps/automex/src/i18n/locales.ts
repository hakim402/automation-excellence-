import type { SiteConfig } from "@automation-excellence/ui/site-types";
import logo from "../../../../brand-kit/automex/assets/logo-header.webp";
import en from "./messages/en.json";

export const siteConfig: SiteConfig = {
  brand: "automex",
  name: "Automex",
  defaultLocale: "en",
  labels: { en },
  logo: logo.src,
};
