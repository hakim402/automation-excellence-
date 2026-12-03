import type { Alternate, Locale, Path } from "@automation-excellence/api-contract/content";
import { scopedPath, supportedLocale } from "./paths";
import type { SiteConfig } from "./types";

const language = { en: "en", prs: "fa-AF", ps: "ps-AF" } satisfies Record<Locale, string>;

export function publishedLanguages(config: SiteConfig, locale: Locale, path: Path, alternates: Alternate[]) {
  const paths = new Map([[locale, path]]);
  for (const alternate of alternates) {
    if (alternate.locale !== locale && supportedLocale(config, alternate.locale) && scopedPath(alternate.path, alternate.locale)) {
      paths.set(alternate.locale, alternate.path);
    }
  }
  return Array.from(paths, ([locale, path]) => ({ locale, path, language: language[locale] }));
}
