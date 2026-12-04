import type { CapabilityCard, Locale, Media, ServiceKey } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { scopedMediaUrl } from "../../site/paths";

export async function serviceCardMedia(
  card: CapabilityCard,
  locale: Locale,
  serviceKey: ServiceKey,
  getPage: ReturnType<typeof createBackendClient>["getPage"],
) {
  if (card.cardMedia) return card.cardMedia;
  const placement = scopedMediaUrl(card.previewMedia?.url, locale) ? card.previewMedia : null;
  let image = placement?.kind === "image" ? placement : null;
  let video = placement?.kind === "video" ? placement : null;

  // A parent placement represents only one asset. Its child page owns the gallery.
  if (card.hasDemo || !video) {
    try {
      const result = await getPage(locale, card.path);
      if (result.kind === "page" && result.page.type === "capability" &&
          result.page.locale === locale && result.page.path === card.path &&
          result.page.content.serviceKey === serviceKey &&
          result.page.content.capabilityRef === card.capabilityRef) {
        const { demos, heroMedia } = result.page.content;
        const assets = [...demos.flatMap(demo => demo.media), heroMedia].filter(
          (asset): asset is Media => !!asset && !!scopedMediaUrl(asset.url, locale),
        );
        image ??= assets.find(asset => asset.kind === "image") ?? null;
        video ??= assets.find(asset => asset.kind === "video") ?? null;
      }
    } catch (error) {
      if (!(error instanceof BackendApiError)) throw error;
    }
  }
  return { image, video };
}
