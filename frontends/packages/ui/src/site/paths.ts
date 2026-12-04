import type { Locale, Path } from "@automation-excellence/api-contract/content";
import type { SiteConfig } from "./types";

const publicPath = /^\/(?:[\p{L}\p{N}_-]+\/)+$/u;

export function supportedLocale(config: SiteConfig, locale: string | undefined): locale is Locale {
  return locale !== undefined && Object.hasOwn(config.labels, locale);
}

export function scopedPath(path: unknown, locale: Locale): path is Path {
  return typeof path === "string" && path.startsWith(`/${locale}/`) && publicPath.test(path) && new TextEncoder().encode(path).length <= 2000;
}

export function scopedMediaUrl(path: string | null | undefined, locale: Locale) {
  const reference = path?.match(/^\/(?:preview\/[a-f0-9]{32}\/)?media\/([A-Za-z0-9_.-]{1,100})\/$/)?.[1];
  return reference && reference !== "." && reference !== ".." ? `${path}?locale=${locale}` : undefined;
}

export function mediaImageSrcSet(source: string | undefined, originalWidth = 1280) {
  if (!source?.startsWith("/media/")) return undefined;
  const smaller = [480, 800].filter(width => width < originalWidth);
  if (smaller.length === 0) return undefined;
  return [...smaller.map(width => `${source}&width=${width} ${width}w`), `${source} ${originalWidth}w`].join(", ");
}
