import type { Locale, Path } from "@automation-excellence/api-contract/content";
import { BackendApiError, type createBackendClient } from "@automation-excellence/api-contract/server";
import { scopedPath, supportedLocale } from "../site/routing";
import type { SiteConfig } from "../site/types";

type Backend = ReturnType<typeof createBackendClient>;
const headers = { "Cache-Control": "no-store" };
const failure = (status: number) => new Response(null, { status, headers });

export async function quoteServices(backend: Backend, locale: Locale) {
  const path = `/${locale}/services/` as const;
  const result = await backend.getPage(locale, path);
  if (result.kind !== "page" || result.page.type !== "services" || result.page.path !== path || result.page.locale !== locale) {
    throw new BackendApiError(404);
  }
  return result.page.content.items.filter(item => scopedPath(item.path, locale)).map(({ serviceKey, title, path }) => ({ serviceKey, title, path }));
}

export async function quoteCapabilities(backend: Backend, locale: Locale, path: Path) {
  const result = await backend.getPage(locale, path);
  if (result.kind !== "page" || result.page.type !== "service" || result.page.path !== path || result.page.locale !== locale) {
    throw new BackendApiError(404);
  }
  return result.page.content.capabilities.filter(item => scopedPath(item.path, locale)).map(({ capabilityRef, title, path }) => ({ capabilityRef, title, path }));
}

export async function quoteOptions(request: Request, rawLocale: string | undefined, config: SiteConfig, getBackend: () => Backend) {
  if (!supportedLocale(config, rawLocale)) return failure(404);
  const path = new URL(request.url).searchParams.get("path");
  try {
    if (!path) return Response.json(await quoteServices(getBackend(), rawLocale), { headers });
    if (!scopedPath(path, rawLocale) || !path.startsWith(`/${rawLocale}/services/`) || path.split("/").length !== 5) return failure(404);
    return Response.json(await quoteCapabilities(getBackend(), rawLocale, path), { headers });
  } catch (error) {
    if (!(error instanceof BackendApiError)) throw error;
    if (!path && error.status === 404) return Response.json([], { headers });
    return failure(error.status === 404 ? 404 : 503);
  }
}

const windows = new Map<string, { until: number; count: number }>();
function limited(key: string) {
  const now = Date.now();
  const window = windows.get(key);
  if (window && window.until > now) return ++window.count > 20;
  for (const [address, entry] of windows) if (entry.until <= now) windows.delete(address);
  if (windows.size >= 10000) return true;
  windows.set(key, { until: now + 60000, count: 1 });
  return false;
}

export async function submitQuote(request: Request, locale: string | undefined, config: SiteConfig, getBackend: () => Backend, origin: string, address: string) {
  if (!supportedLocale(config, locale)) return failure(404);
  if (request.headers.get("Origin") !== origin) return failure(403);
  if (request.headers.get("Content-Type")?.split(";")[0] !== "application/json") return failure(415);
  if (limited(config.brand + "/" + address)) return new Response(null, { status: 429, headers: { ...headers, "Retry-After": "60" } });
  const reader = request.body?.getReader();
  if (!reader) return failure(400);
  const buffer = new Uint8Array(16384);
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (size + value.length > buffer.length) {
        await reader.cancel();
        return failure(413);
      }
      buffer.set(value, size);
      size += value.length;
    }
    const text = new TextDecoder("utf-8", { fatal: true }).decode(buffer.subarray(0, size));
    const payload = JSON.parse(text);
    if (payload?.locale !== locale || typeof payload.submissionId !== "string" || !scopedPath(payload.sourcePath, locale)) return failure(400);
    return await getBackend().submitInquiry(text);
  } catch (error) {
    return failure(error instanceof BackendApiError ? 503 : 400);
  } finally {
    reader.releaseLock();
  }
}
