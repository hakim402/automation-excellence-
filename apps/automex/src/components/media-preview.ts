import type { Locale, Media } from "@automation-excellence/api-contract/content";
import { scopedMediaUrl } from "@automation-excellence/ui/site-routing";
import landscapePoster from "../../../../brand-kit/automex/assets/video-poster-landscape.webp";
import portraitPoster from "../../../../brand-kit/automex/assets/video-poster-portrait.webp";

export function isPortrait(media: Media) {
  return media.width !== null && media.height !== null && media.height > media.width;
}

export function fallbackPoster(media: Media) {
  return (isPortrait(media) ? portraitPoster : landscapePoster).src;
}

export function mediaPreview(media: Media | null, locale: Locale, id: string, title: string) {
  const source = scopedMediaUrl(media?.url, locale);
  if (!media || !source) return undefined;
  if (media.kind === "image") return { media, id, title, source, still: source, posterFallback: undefined };
  const posterFallback = fallbackPoster(media);
  const still = scopedMediaUrl(media.posterUrl, locale) ?? posterFallback;
  return { media, id, title, source, still, posterFallback };
}
