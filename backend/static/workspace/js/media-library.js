for (const preview of document.querySelectorAll("[data-library-preview]")) {
    const unavailable = () => {
        preview.hidden = true;
        preview.parentElement.querySelector("[data-image-fallback]").hidden = false;
    };
    preview.addEventListener("error", unavailable, { once: true });
    if ((preview instanceof HTMLImageElement && preview.complete && !preview.naturalWidth) || preview.error) {
        unavailable();
    }
}

const uploadDialog = document.querySelector("#library-upload-dialog");
const uploadOpener = document.querySelector("[data-open-upload]");

if (uploadOpener && uploadDialog?.showModal) {
    const form = uploadDialog.querySelector("form");
    const zone = form.querySelector("[data-drop-zone]");
    const fileInput = form.querySelector("[data-library-files]");
    const brand = form.elements.brand;
    const queue = form.querySelector("[data-upload-queue]");
    const template = uploadDialog.querySelector("[data-upload-item]");
    const progress = form.querySelector("[data-library-upload-status]");
    const close = form.querySelector("[data-close-upload]");
    const submit = form.querySelector("[data-start-upload]");
    const entries = new Map();
    let uploading = false;
    let completed = false;
    let uncertain = false;

    function updateControls() {
        const pending = Array.from(entries.values()).some(entry => entry.state === "ready" || entry.state === "failed");
        submit.disabled = uploading || !pending;
        close.disabled = uploading;
        brand.disabled = uploading || completed || uncertain;
        fileInput.disabled = uploading;
        close.textContent = completed || uncertain ? "Done" : "Close";
        for (const entry of entries.values()) {
            const finished = entry.state === "uploaded" || entry.state === "unknown";
            entry.title.disabled = uploading || finished;
            entry.remove.hidden = finished;
            entry.remove.disabled = uploading;
        }
    }

    function addFiles(files) {
        if (uploading) return;
        for (const file of files) {
            const key = JSON.stringify([file.name, file.size, file.lastModified]);
            if (entries.has(key)) continue;
            const row = template.content.firstElementChild.cloneNode(true);
            const entry = {
                file, row, title: row.querySelector("input"), remove: row.querySelector("button"),
                status: row.querySelector("[data-file-status]"), state: "ready",
            };
            row.querySelector("[data-file-name]").textContent = file.name;
            row.querySelector("label").append(entry.title);
            entry.title.setAttribute("aria-label", `Title for ${file.name}`);
            entry.title.value = file.name.replace(/\.[^.]+$/, "").slice(0, 180) || file.name.slice(0, 180);
            entry.remove.setAttribute("aria-label", `Remove ${file.name}`);
            entry.remove.addEventListener("click", () => {
                entries.delete(key);
                row.remove();
                updateControls();
                fileInput.focus();
            });
            entries.set(key, entry);
            queue.append(row);
        }
        progress.textContent = "";
        updateControls();
    }

    function setResult(entry, state, message) {
        entry.state = state;
        entry.status.textContent = message;
        entry.row.dataset.uploadState = state;
    }

    async function upload(entry, endpoint) {
        const payload = new FormData();
        payload.append("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
        payload.append("kinds", "image video captions");
        payload.append("title", entry.title.value);
        payload.append("file", entry.file);
        setResult(entry, "ready", "Uploading…");
        try {
            const response = await fetch(endpoint, { method: "POST", body: payload });
            if (response.status === 201) {
                completed = true;
                setResult(entry, "uploaded", "Uploaded");
            } else if (response.status >= 500) {
                uncertain = true;
                setResult(entry, "unknown", "Upload status unknown. Check the library before retrying.");
            } else {
                const result = await response.json().catch(() => ({}));
                setResult(entry, "failed", result.error || "Upload failed. Try again.");
            }
        } catch {
            uncertain = true;
            setResult(entry, "unknown", "Upload status unknown. Check the library before retrying.");
        }
    }

    uploadOpener.addEventListener("click", event => {
        event.preventDefault();
        uploadDialog.showModal();
        brand.focus();
    });
    fileInput.addEventListener("change", () => {
        addFiles(fileInput.files);
        fileInput.value = "";
    });
    zone.addEventListener("dragover", event => {
        event.preventDefault();
        if (!uploading) zone.classList.add("is-dragging");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("is-dragging"));
    zone.addEventListener("drop", event => {
        event.preventDefault();
        zone.classList.remove("is-dragging");
        addFiles(event.dataTransfer.files);
    });
    form.addEventListener("submit", async event => {
        event.preventDefault();
        if (uploading) return;
        const endpoint = brand.selectedOptions[0].dataset.uploadUrl;
        const pending = Array.from(entries.values()).filter(entry => entry.state === "ready" || entry.state === "failed");
        if (!pending.length) return;
        uploading = true;
        updateControls();
        for (const [index, entry] of pending.entries()) {
            progress.textContent = `Uploading ${index + 1} of ${pending.length}…`;
            await upload(entry, endpoint);
        }
        uploading = false;
        const uploaded = pending.filter(entry => entry.state === "uploaded").length;
        progress.textContent = `${uploaded} of ${pending.length} files uploaded.`;
        updateControls();
        close.focus();
    });
    close.addEventListener("click", () => uploadDialog.close());
    uploadDialog.addEventListener("cancel", event => {
        if (uploading) event.preventDefault();
    });
    uploadDialog.addEventListener("close", () => {
        if (completed || uncertain) window.location.reload();
        else uploadOpener.focus();
    });
}
