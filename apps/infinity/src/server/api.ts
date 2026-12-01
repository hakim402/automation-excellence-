import { createBackendClient } from "@automation-excellence/api-contract/server";
import { BACKEND_API_ORIGIN, BACKEND_API_SOCKET, BACKEND_API_TIMEOUT_MS, BACKEND_API_TOKEN } from "astro:env/server";

let backend: ReturnType<typeof createBackendClient> | undefined;

export function getBackend() {
  return (backend ??= createBackendClient({
    origin: BACKEND_API_ORIGIN,
    token: BACKEND_API_TOKEN,
    socketPath: BACKEND_API_SOCKET,
    timeoutMs: BACKEND_API_TIMEOUT_MS,
  }));
}
