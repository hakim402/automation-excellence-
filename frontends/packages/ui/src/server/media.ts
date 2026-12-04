import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { supportedLocale } from "../site/paths";
import type { SiteConfig } from "../site/types";

type GetBackend = () => ReturnType<typeof createBackendClient>;

const mediaReference = /^[A-Za-z0-9_.-]{1,100}$/;
const mediaTypes = new Set(["image/png", "image/jpeg", "image/webp", "video/mp4", "text/vtt"]);
const deliveryHeaders = ["Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"];

export async function serveMedia(config: SiteConfig, request: Request, reference: string | undefined, method: "GET" | "HEAD", getBackend: GetBackend, previewGrant?: string) {
  const locale = new URL(request.url).searchParams.get("locale") ?? undefined;
  const headers = new Headers({ "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" });
  if (!supportedLocale(config, locale) || !reference || !mediaReference.test(reference) || reference === "." || reference === "..") {
    return new Response(null, { status: 404, headers });
  }

  try {
    const selection = new URL(request.url).searchParams.get("width");
    const width = !previewGrant && (selection === "480" || selection === "800") ? selection : undefined;
    const upstream = await getBackend().getMedia(locale, reference, method, request.headers.get("Range") ?? undefined, previewGrant, width);
    const type = upstream.headers.get("Content-Type")?.split(";", 1)[0] ?? "";
    if (upstream.status === 416) {
      await upstream.body?.cancel();
      const contentRange = upstream.headers.get("Content-Range");
      if (contentRange) headers.set("Content-Range", contentRange);
      return new Response(null, { status: 416, headers });
    }
    if (!mediaTypes.has(type)) {
      await upstream.body?.cancel();
      return new Response(null, { status: 404, headers });
    }
    for (const name of deliveryHeaders) {
      const value = upstream.headers.get(name);
      if (value && (name !== "Content-Length" || !upstream.headers.has("Content-Encoding"))) headers.set(name, value);
    }
    return new Response(method === "GET" ? upstream.body : null, { status: upstream.status, headers });
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
    return new Response(null, { status: error.status === 404 || (previewGrant && error.status === 403) ? 404 : 503, headers });
  }
}
