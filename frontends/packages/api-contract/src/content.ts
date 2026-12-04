export type Brand = "automex" | "infinity";
export type Locale = "en" | "prs" | "ps";
export type Path = `/${Locale}/${string}`;
export type ServiceKey =
  | "web"
  | "software"
  | "mobile"
  | "ai-automation"
  | "digital-marketing"
  | "cybersecurity";

export interface Alternate {
  locale: Locale;
  path: Path;
}

export interface Seo {
  title: string | null;
  description: string | null;
}

export interface Media {
  kind: "image" | "video";
  url: `/media/${string}/`;
  alt: string | null;
  caption: string | null;
  width: number | null;
  height: number | null;
  posterUrl: Media["url"] | null;
  tracks: { url: Media["url"]; locale: Locale; label: string }[];
}

export interface Link {
  label: string;
  path: Path;
}

export interface ServiceCard {
  serviceKey: ServiceKey;
  title: string;
  path: Path;
  summary: string;
  cardMedia?: { heroMedia: Media | null; featuredVideo: Media | null };
}

export interface CapabilityCard {
  capabilityRef: string;
  title: string;
  path: Path;
  summary: string;
  hasDemo: boolean;
  bodyHtml: string;
  previewMedia: Media | null;
  cardMedia?: { image: Media | null; video: Media | null };
}

export interface CaseStudyCard {
  title: string;
  path: Path;
  summary: string;
  cover: Media | null;
  supportingImages?: [Media, Media] | [];
}

interface HomeSection {
  heading: string;
  summary: string;
  action: Link | null;
  media: Media | null;
}

interface PageContent {
  home: {
    hero: HomeSection;
    services: HomeSection & { items: ServiceCard[] };
    featuredWork: HomeSection & { items: CaseStudyCard[] };
    contact: HomeSection;
  };
  services: { bodyHtml: string; items: ServiceCard[] };
  service: {
    serviceKey: ServiceKey;
    goal: string;
    bodyHtml: string;
    featuredVideo: Media | null;
    heroMedia: Media | null;
    capabilities: CapabilityCard[];
  };
  capability: {
    serviceKey: ServiceKey;
    capabilityRef: string;
    summary: string;
    bodyHtml: string;
    demos: { caption: string; description: string | null; media: Media[] }[];
    heroMedia: Media | null;
  };
  work: { bodyHtml: string; items: CaseStudyCard[] };
  caseStudy: { summary: string; bodyHtml: string; relatedServices: ServiceCard[]; media: Media[] };
  about: { bodyHtml: string };
  contact: { bodyHtml: string };
  privacy: { bodyHtml: string };
}

export type Page = {
  [Kind in keyof PageContent]: {
    type: Kind;
    locale: Locale;
    path: Path;
    title: string;
    seo: Seo;
    alternates: Alternate[];
    content: PageContent[Kind];
  };
}[keyof PageContent];

export type PageResult = { kind: "page"; page: Page } | { kind: "redirect"; to: Path };
