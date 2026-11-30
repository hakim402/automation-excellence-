import type { Alternate, Link, Locale, Media, Page, Path, Seo } from "./content";

export interface Site {
  locale: Locale;
  direction: "ltr" | "rtl";
  siteName: string;
  publicEmail: string | null;
  publicPhone: string | null;
  logo: (Media & { kind: "image" }) | null;
  headerLinks: Link[];
  footerLinks: Link[];
  seoDefaults: Seo;
}

export interface Sitemap {
  entries: { path: Path; alternates: Alternate[] }[];
}

export interface PreviewRequest {
  locale: Locale;
  grant: string;
}

export interface Preview {
  page: Page;
  site: Site;
}
