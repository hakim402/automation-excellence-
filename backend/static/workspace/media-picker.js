const picker = document.querySelector("[data-media-picker]");

if (picker?.showModal) {
    const search = picker.querySelector("#picker-search");
    const choices = picker.querySelector("[data-picker-choices]");
    const preview = picker.querySelector("[data-picker-preview]");
    let select;
    let selected;
    let active;

    function renderPreview() {
        preview.replaceChildren();
        if (!active || !active.value) {
            preview.textContent = "No media selected.";
            return;
        }
        const title = document.createElement("strong");
        title.textContent = active.textContent;
        const { kind, caption, preview: url, demoUrl } = active.dataset;
        if (kind === "image" || kind === "video") {
            const media = document.createElement(kind === "image" ? "img" : "video");
            if (kind === "video") {
                media.controls = true;
                media.preload = "metadata";
            } else {
                media.alt = active.textContent.trim();
            }
            media.src = url;
            preview.append(media);
        }
        preview.append(title);
        if (caption) {
            const text = document.createElement("p");
            text.textContent = caption;
            preview.append(text);
        }
        if (demoUrl) {
            const link = document.createElement("a");
            link.href = demoUrl;
            link.target = "_blank";
            link.rel = "noopener";
            link.textContent = "Open work demo";
            preview.append(link);
        }
    }

    function renderChoices() {
        const query = search.value.trim().toLocaleLowerCase();
        choices.replaceChildren();
        for (const option of select.options) {
            const name = option.value ? option.textContent.trim() : "Clear selection";
            if (option.disabled || (query && !name.toLocaleLowerCase().includes(query))) continue;
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = name;
            button.value = option.value;
            button.setAttribute("aria-pressed", String(selected.has(option.value)));
            button.addEventListener("click", () => {
                if (!select.multiple) selected.clear();
                if (selected.has(option.value)) selected.delete(option.value);
                else selected.add(option.value);
                active = option;
                for (const choice of choices.children) {
                    choice.setAttribute("aria-pressed", String(selected.has(choice.value)));
                }
                renderPreview();
            });
            choices.append(button);
        }
        if (!choices.childElementCount) choices.textContent = "No matching choices.";
    }

    for (const field of document.querySelectorAll("select[data-picker]")) {
        const opener = document.createElement("button");
        opener.type = "button";
        opener.className = "workspace-control workspace-picker-open";
        opener.textContent = `Browse ${field.dataset.picker.toLocaleLowerCase()}`;
        const group = field.closest("section")?.querySelector("h2")?.textContent.trim();
        if (group) opener.setAttribute("aria-label", `${opener.textContent} · ${group}`);
        opener.addEventListener("click", () => {
            select = field;
            active = field.selectedOptions[0];
            selected = new Set(Array.from(field.selectedOptions, option => option.value));
            picker.returnValue = "";
            picker.querySelector("[data-picker-placement]").textContent = field.labels[0]?.textContent.trim() ?? field.dataset.picker;
            search.value = "";
            renderChoices();
            renderPreview();
            picker.showModal();
            search.focus();
        });
        field.after(opener);
    }
    search.addEventListener("input", renderChoices);
    picker.addEventListener("close", () => {
        preview.replaceChildren();
        if (picker.returnValue !== "apply") return;
        for (const option of select.options) option.selected = selected.has(option.value);
        select.dispatchEvent(new Event("change", { bubbles: true }));
    });
}
