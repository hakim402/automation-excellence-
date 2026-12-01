import type { SiteConfig } from "@automation-excellence/ui/site-types";
import logo from "../../../../brand-kit/infinity/assets/logo-header.webp";
import en from "./messages/en.json";
import prs from "./messages/prs.json";
import ps from "./messages/ps.json";

export const siteConfig: SiteConfig = {
  brand: "infinity",
  name: "Infinity",
  defaultLocale: "prs",
  labels: { en, prs, ps },
  logo: logo.src,
};
