const picker = document.querySelector("[data-media-picker]");

if (picker?.showModal) {
    const search = picker.querySelector("#picker-search");
    const typeFilter = picker.querySelector("#picker-type");
    const resultCount = picker.querySelector("[data-picker-count]");
    const clear = picker.querySelector("[data-picker-clear]");
    const initialLimit = 5;
    const choices = picker.querySelector("[data-picker-choices]");
    const preview = picker.querySelector("[data-picker-preview]");
    const upload = picker.querySelector("[data-picker-upload]");
    const uploadForm = upload.querySelector("form");
    const uploadStatus = upload.querySelector("[data-upload-status]");
    const formats = { image: ".jpg,.jpeg,.png,.webp", video: ".mp4", captions: ".vtt" };
    let uploading = false;
    let select;
    let selected;
    let active;

    function clearPreview() {
        const video = preview.querySelector("video");
        if (video) {
            video.pause();
            video.removeAttribute("src");
            video.load();
        }
        preview.replaceChildren();
    }

    function renderPreview() {
        clearPreview();
        clear.hidden = selected.size === 0;
        if (!active || !active.value) {
            preview.textContent = "No media selected.";
            return;
        }
        const title = document.createElement("strong");
        title.textContent = active.textContent;
        const { kind, caption, preview: url, demoUrl } = active.dataset;
        if (kind === "image") {
            const image = document.createElement("img");
            image.alt = active.textContent.trim();
            image.src = url;
            preview.append(image);
        } else if (kind === "video") {
            const play = document.createElement("button");
            play.type = "button";
            play.className = "workspace-control";
            play.textContent = "Play video preview";
            play.addEventListener("click", () => {
                const video = document.createElement("video");
                video.controls = true;
                video.playsInline = true;
                video.src = url;
                play.replaceWith(video);
                video.focus();
                video.play().catch(() => {});
            });
            preview.append(play);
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
        const matches = Array.from(select.options).filter(option =>
            option.value && !option.disabled &&
            (!select.dataset.pickerKind || select.dataset.pickerKind === option.dataset.kind) &&
            (!typeFilter.value || typeFilter.value === option.dataset.kind) &&
            option.textContent.toLocaleLowerCase().includes(query)
        );
        if (!query) matches.sort((a, b) => Number(selected.has(b.value)) - Number(selected.has(a.value)));
        const visible = query ? matches : matches.slice(0, initialLimit);
        resultCount.textContent = visible.length < matches.length
            ? `Showing 5 of ${matches.length}. Search by title for more.`
            : `${matches.length} ${matches.length === 1 ? "result" : "results"}`;
        for (const option of visible) {
            const name = option.textContent.trim();
            const button = document.createElement("button");
            button.type = "button";
            if (option.dataset.kind === "image" && option.dataset.preview) {
                const thumb = document.createElement("img");
                thumb.src = option.dataset.preview;
                thumb.alt = "";
                thumb.loading = "lazy";
                button.append(thumb);
            }
            button.append(document.createTextNode(name));
            button.value = option.value;
            button.setAttribute("aria-pressed", String(selected.has(option.value)));
            button.addEventListener("click", () => {
                if (!select.multiple) selected.clear();
                if (selected.has(option.value)) selected.delete(option.value);
                else selected.add(option.value);
                active = selected.has(option.value) ? option : Array.from(select.options).find(item => selected.has(item.value));
                for (const choice of choices.children) {
                    choice.setAttribute("aria-pressed", String(selected.has(choice.value)));
                }
                renderPreview();
            });
            choices.append(button);
        }
        if (!visible.length) {
            choices.textContent = typeFilter.value === "captions" && !select.dataset.uploadKinds?.includes("captions")
                ? "Attach caption files to the video in its Work Demo."
                : "No matching media. Try another title or file type.";
        }
    }

    function renderPlacement(panel, options) {
        const list = panel.querySelector("[data-placement-list]");
        const template = panel.querySelector("[data-placement-row]");
        list.replaceChildren();
        for (const option of options) {
            const row = template.content.firstElementChild.cloneNode(true);
            const title = option.textContent.trim();
            const text = row.querySelector("strong");
            const link = row.querySelector("a");
            if (option.dataset.demoUrl) {
                link.hidden = false;
                link.href = option.dataset.demoUrl;
                link.textContent = title;
                link.setAttribute("aria-label", `Open work demo: ${title}`);
            } else {
                text.hidden = false;
                text.textContent = title;
            }
            if (option.dataset.kind === "image" && option.dataset.preview) {
                const image = row.querySelector("img");
                image.addEventListener("load", () => {
                    image.hidden = false;
                    row.querySelector("svg").classList.add("has-thumbnail");
                }, { once: true });
                image.src = option.dataset.preview;
            }
            list.append(row);
        }
        panel.querySelector("[data-placement-empty]").hidden = options.length > 0;
    }

    function setupField(field) {
        const opener = document.createElement("button");
        opener.type = "button";
        opener.className = "workspace-control workspace-picker-open";
        opener.setAttribute("aria-haspopup", "dialog");
        const panel = field.closest("[data-placement-panel]");
        const fieldLabel = field.labels[0];
        const placement = fieldLabel?.textContent.trim() || field.dataset.picker;
        opener.textContent = `Browse ${field.dataset.picker.toLocaleLowerCase()}`;
        if (field.closest("[data-page-editor], [data-demo-media]")) {
            const updateLabel = () => {
                const options = Array.from(field.selectedOptions).filter(option => option.value);
                if (panel) {
                    const subject = field.name === "media_cover" ? "cover" : "media";
                    opener.textContent = field.multiple ? "Manage gallery" : `${options.length ? "Change" : "Choose"} ${subject}`;
                    opener.setAttribute("aria-label", field.name === "media_cover"
                        ? opener.textContent : `${opener.textContent} · ${placement}`);
                    renderPlacement(panel, options);
                } else {
                    opener.textContent = options.length ? options.map(option => option.textContent).join(", ") : "Choose media";
                    opener.setAttribute("aria-label", `${placement}: ${opener.textContent}. Browse media`);
                }
            };
            opener.id = field.id + "-browse";
            if (fieldLabel) fieldLabel.htmlFor = opener.id;
            for (const attribute of ["aria-describedby", "aria-invalid"]) {
                if (field.hasAttribute(attribute)) opener.setAttribute(attribute, field.getAttribute(attribute));
            }
            for (const link of document.querySelectorAll(`[data-form-errors] a[href="#${CSS.escape(field.id)}"]`)) {
                link.hash = opener.id;
            }
            field.hidden = true;
            field.addEventListener("change", updateLabel);
            window.addEventListener("pageshow", updateLabel);
            updateLabel();
        } else {
            opener.setAttribute("aria-label", `${opener.textContent} · ${placement}`);
        }
        opener.addEventListener("click", () => {
            select = field;
            active = field.selectedOptions[0];
            selected = new Set(Array.from(field.selectedOptions, option => option.value).filter(Boolean));
            picker.returnValue = "";
            picker.querySelector("[data-picker-placement]").textContent = placement;
            search.value = "";
            typeFilter.value = "";
            typeFilter.closest(".workspace-field").hidden = Boolean(field.dataset.pickerKind);
            const kinds = (field.dataset.uploadKinds || "").split(" ").filter(Boolean);
            upload.hidden = !kinds.length;
            upload.open = false;
            uploadForm.reset();
            uploadForm.elements.file.accept = kinds.map(kind => formats[kind]).join(",");
            uploadStatus.textContent = "";
            renderChoices();
            renderPreview();
            picker.showModal();
            search.focus();
        });
        if (panel) {
            const heading = panel.querySelector("[data-placement-heading]");
            if (fieldLabel) heading.append(fieldLabel);
            heading.append(opener);
        } else {
            field.after(opener);
        }
    }
    document.querySelectorAll("select[data-picker]").forEach(setupField);
    picker.addEventListener("workspace:register-media-field", event => setupField(event.detail));

    uploadForm.addEventListener("submit", async event => {
        event.preventDefault();
        if (uploading) return;
        const field = select;
        const payload = new FormData(uploadForm);
        payload.set("kinds", field.dataset.uploadKinds);
        const button = event.submitter;
        uploading = true;
        button.disabled = true;
        uploadStatus.textContent = "Uploading…";
        try {
            const response = await fetch(uploadForm.action, {method: "POST", body: payload});
            const asset = await response.json();
            if (!response.ok) throw new Error(asset.error || "Upload failed.");
            for (const candidate of document.querySelectorAll("select[data-upload-kinds]")) {
                if (!candidate.dataset.uploadKinds.split(" ").includes(asset.kind)) continue;
                const value = candidate.dataset.assetKeys === "typed" ? `${asset.kind}:${asset.id}` : String(asset.id);
                const option = new Option(asset.title, value);
                option.dataset.kind = asset.kind;
                option.dataset.preview = asset.preview;
                candidate.add(option);
                if (candidate === field) {
                    active = option;
                    if (!field.multiple) selected.clear();
                    selected.add(value);
                }
            }
            uploadForm.reset();
            typeFilter.value = asset.kind;
            search.value = asset.title;
            renderChoices();
            renderPreview();
            uploadStatus.textContent = "Uploaded. Use selection to attach it to this record.";
        } catch (error) {
            uploadStatus.textContent = error.message;
        } finally {
            button.disabled = false;
            uploading = false;
        }
    });
    picker.addEventListener("cancel", event => { if (uploading) event.preventDefault(); });
    clear.addEventListener("click", () => {
        selected.clear();
        active = null;
        renderChoices();
        renderPreview();
        search.focus();
    });
    typeFilter.addEventListener("change", renderChoices);
    search.addEventListener("input", renderChoices);
    picker.addEventListener("close", clearPreview);
    picker.querySelector('form[method="dialog"]').addEventListener("submit", event => {
        if (uploading) {
            event.preventDefault();
            return;
        }
        if (event.submitter?.value !== "apply") return;
        if (select.multiple) {
            for (const option of select.options) option.selected = selected.has(option.value);
        } else {
            select.value = active?.value || "";
        }
        select.dispatchEvent(new Event("change", { bubbles: true }));
    });
}
