for (const preview of document.querySelectorAll("[data-seo-preview]")) {
    const form = preview.closest("form");
    const seo = form.elements.seo_title;
    const heading = form.elements.hero_heading;
    const title = form.elements.title;
    const brand = preview.dataset.siteName.trim();
    const normalizedBrand = brand.toLowerCase();
    const update = () => {
        const text = seo.value.trim() || preview.dataset.fallbackTitle.trim() ||
            heading?.value.trim() || title?.value.trim() || "";
        const normalizedTitle = text.toLowerCase();
        const hasBrand = normalizedTitle === normalizedBrand ||
            (normalizedTitle.endsWith(normalizedBrand) &&
                /[|·–—:\-]$/.test(normalizedTitle.slice(0, -normalizedBrand.length).trimEnd()));
        preview.querySelector("output").textContent = text
            ? (hasBrand ? text : `${text} · ${brand}`)
            : "Uses each page’s title when no SEO title is set.";
    };
    update();
    preview.hidden = false;
    for (const input of [seo, heading, title]) input?.addEventListener("input", update);
    window.addEventListener("pageshow", update);
}
