import type { ImageMetadata } from "astro";
import type { Brand, Locale, Page, ServiceKey } from "@automation-excellence/api-contract/content";
import type { Site } from "@automation-excellence/api-contract/site";

export interface SiteMessages {
  skip: string;
  navigation: string;
  footerLinks: string;
  openMenu: string;
  closeMenu: string;
  languages: string;
  changeLanguage: string;
  quote: string;
  home: string;
  homeServices: string;
  homeWork: string;
  homeContact: string;
  capabilities: string;
  viewWork: string;
  workExamples: string;
  backToServices: string;
  backToService: string;
  discussProject: string;
  serviceOverview: string;
  capabilityOverview: string;
  viewCapability: string;
  notFound: string;
  unavailable: string;
  notFoundDetail: string;
  unavailableDetail: string;
  retryPage: string;
  footerSummary: string;

  servicesTitle: string;
  serviceCatalog: string;
  exploreServices: string;
  exploreCapabilities: string;
  exploreExamples: string;
  discussCapability: string;
  overview: string;
  featuredMedia: string;
  featuredVideo: string;
  playFeaturedVideo: string;
  viewFeaturedImage: string;
  readMore: string;
  playVideo: string;
  viewImage: string;
  imageGallery: string;
  videos: string;
  closePreview: string;
  close: string;
}

export interface SiteConfig {
  brand: Brand;
  name: string;
  defaultLocale: Locale;
  labels: Partial<Record<Locale, SiteMessages>> & { en: SiteMessages };
  logo: string;
  socialPreview: string;
  sitemapStylesheet?: `/${string}.css`;
}

export type QuoteContent = Extract<Page, { type: "home" }>["content"]["contact"];

export type ContentRoute = {
  locale: Locale;
  preview?: boolean;
} & ({ status: 200; site: Site; page: Page; directoryQuote?: QuoteContent } | { status: 404 | 503; site?: Site; page?: never; directoryQuote?: never });

export interface SiteArtwork {
  home: ImageMetadata;
  services: Record<ServiceKey, ImageMetadata>;
  portraitPoster: string;
  landscapePoster?: string;
}
