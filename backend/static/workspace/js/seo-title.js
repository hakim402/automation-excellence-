function seoTitleWords(text) {
    return ` ${text.normalize("NFKC").toLowerCase()
        .replaceAll("ي", "ی")
        .replace(/[\u200c-\u200f]/gu, "")
        .replace(/[^\p{L}\p{M}\p{N}]+/gu, " ").trim()} `;
}

for (const preview of document.querySelectorAll("[data-seo-preview]")) {
    const form = preview.closest("form");
    const seo = form.elements.seo_title;
    const heading = form.elements.hero_heading;
    const title = form.elements.title;
    const name = preview.dataset.siteName.trim();
    const labels = preview.dataset.brand === "infinity" ? [name, "Infinity", "اینفینیتی"] : [name, "Automex"];
    const update = () => {
        const text = seo.value.trim() || preview.dataset.fallbackTitle.trim() ||
            heading?.value.trim() || title?.value.trim() || "";
        const words = seoTitleWords(text);
        const hasBrand = labels.some(label => label && words.includes(seoTitleWords(label)));
        preview.querySelector("output").textContent = text
            ? (!name || hasBrand ? text : `${text} · ${name}`)
            : "Uses each page’s title when no SEO title is set.";
    };
    update();
    preview.hidden = false;
    for (const input of [seo, heading, title]) input?.addEventListener("input", update);
    window.addEventListener("pageshow", update);
}
