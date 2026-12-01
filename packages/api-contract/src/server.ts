import { Agent, fetch } from "undici";
import type { Locale, PageResult, Path } from "./content";
import type { Site } from "./site";

interface BackendConfig {
  origin?: string;
  token?: string;
  socketPath?: string;
}

export class BackendApiError extends Error {
  constructor(public readonly status: number) {
    super(`Backend API request failed (${status})`);
    this.name = "BackendApiError";
  }
}

export function createBackendClient({ origin, token, socketPath }: BackendConfig) {
  const base = URL.parse(origin ?? "");
  const loopback = base && ["127.0.0.1", "localhost", "[::1]"].includes(base.hostname);
  const secureTransport = base?.protocol === "https:" || (base?.protocol === "http:" && loopback);
  if (!base || !token || !secureTransport || base.href !== `${base.origin}/` || base.username || base.password) {
    throw new BackendApiError(503);
  }

  const dispatcher = socketPath ? new Agent({ connect: { socketPath } }) : undefined;

  async function getJson<T>(url: URL): Promise<T> {
    try {
      const response = await fetch(url, {
        dispatcher,
        headers: { Accept: "application/json", Authorization: `Bearer ${token}` },
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(5_000),
      });
      if (!response.ok) {
        await response.body?.cancel();
        throw new BackendApiError(response.status);
      }
      return await response.json() as T;
    } catch (error) {
      if (error instanceof BackendApiError) throw error;
      throw new BackendApiError(503);
    }
  }

  return {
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
  };
}
