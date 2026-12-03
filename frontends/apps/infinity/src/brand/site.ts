import type { SiteArtwork, SiteConfig } from "@automation-excellence/ui/site-types";
import english from "@automation-excellence/ui/messages/en";
import logo from "./assets/identity/header-logo.webp";
import socialPreview from "./assets/identity/social-preview.jpg";
import home from "./assets/home/hero.png";
import portraitPoster from "./assets/video/portrait-poster.webp";
import { serviceArtwork } from "./service-artwork";
import prs from "./messages/prs.json";
import ps from "./messages/ps.json";

export const siteConfig: SiteConfig = {
  brand: "infinity",
  name: "Infinity",
  defaultLocale: "prs",
  labels: {
    en: { ...english, footerSummary: "Technology services for businesses and organizations in Afghanistan." },
    prs,
    ps,
  },
  logo: logo.src,
  socialPreview: socialPreview.src,
  sitemapStylesheet: "/sitemap.css",
};

export const artwork: SiteArtwork = {
  home,
  services: serviceArtwork,
  portraitPoster: portraitPoster.src,
};
