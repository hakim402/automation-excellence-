import node from "@astrojs/node";
import { defineConfig, envField } from "astro/config";

export default defineConfig({
  site: process.env.SITE_ORIGIN ?? "https://infinity-solutions.pro",
  output: "server",
  adapter: node({ mode: "standalone" }),
  server: { host: "127.0.0.1", port: 4322 },
  session: {
    cookie: { name: "infinity_preview", path: "/preview/", sameSite: "lax", maxAge: 300 },
    ttl: 300,
  },
  env: {
    schema: {
      BACKEND_API_ORIGIN: envField.string({ context: "server", access: "secret", optional: true }),
      BACKEND_API_TOKEN: envField.string({ context: "server", access: "secret", optional: true }),
      BACKEND_API_SOCKET: envField.string({ context: "server", access: "secret", optional: true }),
      BACKEND_API_TIMEOUT_MS: envField.number({ context: "server", access: "secret", optional: true, int: true, min: 1, max: 60_000 }),
    },
  },
});
