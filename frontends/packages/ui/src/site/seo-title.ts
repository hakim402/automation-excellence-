import type { Brand } from "@automation-excellence/api-contract/content";

function titleWords(text: string) {
  return ` ${text.normalize("NFKC").toLowerCase()
    .replaceAll("ي", "ی")
    .replace(/[\u200c-\u200f]/gu, "")
    .replace(/[^\p{L}\p{M}\p{N}]+/gu, " ").trim()} `;
}

export function formatSeoTitle(title: string, siteName: string, brand: Brand): string {
  const cleanTitle = title.trim();
  const name = siteName.trim();
  if (!cleanTitle) return name;
  if (!name) return cleanTitle;

  const words = titleWords(cleanTitle);
  const labels = brand === "infinity" ? [name, "Infinity", "اینفینیتی"] : [name, "Automex"];
  return labels.some(label => words.includes(titleWords(label))) ? cleanTitle : `${cleanTitle} · ${name}`;
}
