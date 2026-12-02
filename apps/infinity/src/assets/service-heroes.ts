import type { ImageMetadata } from "astro";
import type { ServiceKey } from "@automation-excellence/api-contract/content";
import automation from "./service-heroes/ai-automation.webp";
import cybersecurity from "./service-heroes/cybersecurity.webp";
import marketing from "./service-heroes/digital-marketing.webp";
import mobile from "./service-heroes/mobile.webp";
import software from "./service-heroes/software.webp";
import web from "./service-heroes/web.webp";

export { default as portraitPoster } from "./service-heroes/portrait-poster.webp";

export const serviceHeroes = {
  web,
  software,
  mobile,
  "ai-automation": automation,
  "digital-marketing": marketing,
  cybersecurity,
} satisfies Record<ServiceKey, ImageMetadata>;
