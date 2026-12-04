export function formatSeoTitle(title: string, siteName: string): string {
  const cleanTitle = title.trim();
  const brand = siteName.trim();
  const normalizedBrand = brand.toLowerCase();
  const normalizedTitle = cleanTitle.toLowerCase();
  if (!cleanTitle) return brand;
  if (!brand || normalizedTitle === normalizedBrand) return cleanTitle;
  if (normalizedTitle.endsWith(normalizedBrand)) {
    const prefix = normalizedTitle.slice(0, -normalizedBrand.length).trimEnd();
    if (/[|·–—:\-]$/.test(prefix)) return cleanTitle;
  }
  return `${cleanTitle} · ${brand}`;
}
