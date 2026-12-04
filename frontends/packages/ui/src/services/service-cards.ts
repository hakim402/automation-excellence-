import type { ImageMetadata } from "astro";
import type { Locale, ServiceCard, ServiceKey } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { scopedPath } from "../site/paths";
import { mediaPreview, type VideoPosters } from "../media/media-preview";

export interface ServiceCardAssets {
  serviceArtwork: Record<ServiceKey, ImageMetadata>;
  posters: VideoPosters;
  getPage: ReturnType<typeof createBackendClient>["getPage"];
}

export function loadServiceCards(
  items: ServiceCard[], locale: Locale, prefix: "home" | "directory", fallback: ImageMetadata,
  { serviceArtwork, posters, getPage }: ServiceCardAssets,
) {
  return Promise.all(
    items.filter(item => scopedPath(item.path, locale)).map(async (item, index) => {
      const id = `${prefix}-service-${index + 1}`;
      const art = serviceArtwork[item.serviceKey]?.src ?? fallback.src;
      let media = item.cardMedia;
      if (!media) {
        try {
          const result = await getPage(locale, item.path);
          if (result.kind === "page" && result.page.type === "service" &&
              result.page.locale === locale && result.page.path === item.path &&
              result.page.content.serviceKey === item.serviceKey) {
            media = result.page.content;
          }
        } catch (error) {
          if (!(error instanceof BackendApiError)) throw error;
        }
      }
      const cardPosters = { ...posters, landscape: art };
      const image = mediaPreview(media?.heroMedia ?? null, locale, `${id}-hero`, item.title, cardPosters);
      const featured = mediaPreview(media?.featuredVideo ?? null, locale, `${id}-video`, item.title, cardPosters);
      const video = [image, featured].find(asset => asset?.media.kind === "video");
      return { ...item, id, art, image: image?.still ?? video?.still ?? art, video };
    }),
  );
}
