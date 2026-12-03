const picker = document.querySelector("[data-media-picker]");

if (picker?.showModal) {
    const search = picker.querySelector("#picker-search");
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
        field.after(opener);
    }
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
                const value = (candidate.dataset.uploadPrefix || "") + asset.id;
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
            search.value = "";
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
    picker.querySelector('form[method="dialog"]').addEventListener("submit", event => {
        if (uploading) event.preventDefault();
    });
    search.addEventListener("input", renderChoices);
    picker.addEventListener("close", () => {
        clearPreview();
        if (picker.returnValue !== "apply") return;
        for (const option of select.options) option.selected = selected.has(option.value);
        select.dispatchEvent(new Event("change", { bubbles: true }));
    });
}
