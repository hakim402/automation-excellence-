import type { SiteArtwork, SiteConfig } from "@automation-excellence/ui/site-types";
import english from "@automation-excellence/ui/messages/en";
import logo from "./assets/identity/header-logo.webp";
import socialPreview from "./assets/identity/social-preview.jpg";
import home from "./assets/home/hero.png";
import portraitPoster from "./assets/video/portrait-poster.webp";
import landscapePoster from "./assets/video/landscape-poster.webp";
import { serviceArtwork } from "./service-artwork";

export const siteConfig: SiteConfig = {
  brand: "automex",
  name: "Automex",
  defaultLocale: "en",
  labels: {
    en: { ...english, footerSummary: "Technology services for international businesses." },
  },
  logo: logo.src,
  socialPreview: socialPreview.src,
};

export const artwork: SiteArtwork = {
  home,
  services: serviceArtwork,
  portraitPoster: portraitPoster.src,
  landscapePoster: landscapePoster.src,
};
