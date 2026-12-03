import { createAstroConfig } from "../../config/astro.mjs";

export default createAstroConfig({
  origin: "https://automex.tech",
  port: 4321,
  previewCookie: "automex_preview",
});
