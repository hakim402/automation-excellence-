import type { ImageMetadata } from "astro";
import type { ServiceKey } from "@automation-excellence/api-contract/content";
import automation from "./assets/services/ai-automation.webp";
import cybersecurity from "./assets/services/cybersecurity.webp";
import marketing from "./assets/services/digital-marketing.webp";
import mobile from "./assets/services/mobile.webp";
import software from "./assets/services/software.webp";
import web from "./assets/services/web.webp";

export const serviceArtwork = {
  web,
  software,
  mobile,
  "ai-automation": automation,
  "digital-marketing": marketing,
  cybersecurity,
} satisfies Record<ServiceKey, ImageMetadata>;
