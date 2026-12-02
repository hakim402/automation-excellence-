import type { Locale, Media } from "@automation-excellence/api-contract/content";
import { scopedMediaUrl } from "../site/routing";

export interface VideoPosters {
  landscape: string;
  portrait: string;
}

export function isPortrait(media: Media) {
  return media.width !== null && media.height !== null && media.height > media.width;
}

export function fallbackPoster(media: Media, posters: VideoPosters) {
  return isPortrait(media) ? posters.portrait : posters.landscape;
}

export function mediaPreview(media: Media | null, locale: Locale, id: string, title: string, posters: VideoPosters) {
  const source = scopedMediaUrl(media?.url, locale);
  if (!media || !source) return undefined;
  if (media.kind === "image") return { media, id, title, source, still: source, posterFallback: undefined };
  const posterFallback = fallbackPoster(media, posters);
  const still = scopedMediaUrl(media.posterUrl, locale) ?? posterFallback;
  return { media, id, title, source, still, posterFallback };
}
