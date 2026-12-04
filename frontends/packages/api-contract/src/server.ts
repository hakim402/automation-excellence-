import { Agent, fetch } from "undici";
import type { Locale, PageResult, Path } from "./content";
import type { Preview, PreviewRequest, Site, Sitemap } from "./site";

interface BackendConfig {
  origin?: string;
  token?: string;
  socketPath?: string;
  timeoutMs?: number;
}

interface MediaRequest {
  method: "GET" | "HEAD";
  range?: string;
  previewGrant?: string;
  signal: AbortSignal;
}

export class BackendApiError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`Backend API request failed (${status})`);
    this.name = "BackendApiError";
    this.status = status;
  }
}

export function createBackendClient({ origin, token, socketPath, timeoutMs = 5_000 }: BackendConfig) {
  const base = URL.parse(origin ?? "");
  const loopback = base && ["127.0.0.1", "localhost", "[::1]"].includes(base.hostname);
  const secureTransport = base?.protocol === "https:" || (base?.protocol === "http:" && loopback);
  if (!base || !token || !secureTransport || base.href !== `${base.origin}/` || base.username || base.password) {
    throw new BackendApiError(503);
  }

  const dispatcher = socketPath ? new Agent({ connect: { socketPath } }) : undefined;

  async function request(url: URL, { media, body, allow = [] }: { media?: MediaRequest; body?: string; allow?: number[] } = {}) {
    try {
      const headers: Record<string, string> = { Accept: media ? "*/*" : "application/json", Authorization: `Bearer ${token}` };
      if (body !== undefined) headers["Content-Type"] = "application/json";
      if (media) headers["Accept-Encoding"] = "identity";
      if (media?.range) headers.Range = media.range;
      if (media?.previewGrant) headers["X-Preview-Grant"] = media.previewGrant;
      const response = await fetch(url, {
        method: body !== undefined ? "POST" : media?.method ?? "GET",
        body,
        dispatcher,
        headers,
        cache: "no-store",
        redirect: "error",
        signal: media?.signal ?? AbortSignal.timeout(timeoutMs),
      });
      if (!response.ok && !allow.includes(response.status)) {
        await response.body?.cancel();
        throw new BackendApiError(response.status);
      }
      return response;
    } catch (error) {
      if (error instanceof BackendApiError) throw error;
      throw new BackendApiError(503);
    }
  }

  async function getJson<T>(url: URL, body?: string): Promise<T> {
    const response = await request(url, { body });
    try {
      return await response.json() as T;
    } catch {
      throw new BackendApiError(503);
    }
  }

  return {
    async submitInquiry(body: string) {
      const upstream = await request(new URL("/api/v1/inquiries/", base), { body, allow: [400, 409, 422, 429] });
      const headers = new Headers({ "Content-Type": "application/json", "Cache-Control": "no-store" });
      const retry = upstream.headers.get("Retry-After");
      if (retry) headers.set("Retry-After", retry);
      return new Response(upstream.body, { status: upstream.status, headers });
    },
    getPreview(selection: PreviewRequest) {
      return getJson<Preview>(new URL("/api/v1/preview/", base), JSON.stringify(selection));
    },
    getSitemap(locale: Locale) {
      const url = new URL("/api/v1/sitemap/", base);
      url.searchParams.set("locale", locale);
      return getJson<Sitemap>(url);
    },
    getSite(locale: Locale) {
      const url = new URL("/api/v1/site/", base);
      url.searchParams.set("locale", locale);
      return getJson<Site>(url);
    },
    getPage(locale: Locale, path: Path) {
      const url = new URL("/api/v1/page/", base);
      url.search = new URLSearchParams({ locale, path }).toString();
      return getJson<PageResult>(url);
    },
    async getMedia(locale: Locale, reference: string, method: "GET" | "HEAD", range?: string, previewGrant?: string, width?: string) {
      const url = new URL(`/api/v1/media/${encodeURIComponent(reference)}/`, base);
      url.searchParams.set("locale", locale);
      if (width) url.searchParams.set("width", width);
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), timeoutMs);
      try {
        return await request(url, { media: { method, range, previewGrant, signal: controller.signal }, allow: [416] });
      } finally {
        clearTimeout(timeout);
      }
    },
  };
}
