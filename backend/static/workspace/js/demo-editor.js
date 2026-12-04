const demoMedia = document.querySelector("[data-demo-media]");

if (demoMedia && typeof HTMLDialogElement.prototype.showModal === "function") {
    const add = demoMedia.querySelector("[data-add-media]");
    const list = demoMedia.querySelector("[data-media-list]");
    const dialogs = demoMedia.querySelector("[data-media-dialogs]");
    const picker = document.querySelector("[data-media-picker]");
    const limit = Number(demoMedia.dataset.mediaLimit);
    const slots = [];

    function updateListState() {
        const count = slots.filter(slot => !slot.row.hidden).length;
        add.hidden = count >= limit;
        demoMedia.querySelector("[data-media-empty]").hidden = count > 0;
        demoMedia.querySelector("[data-media-limit-message]").hidden = count < limit;
    }

    function registerDialog(dialog) {
        const fields = Array.from(dialog.querySelectorAll("select, input"));
        const [asset, alt, decorative, poster, speech, ...tracks] = fields;
        const row = demoMedia.querySelector("[data-media-row]").content.firstElementChild.cloneNode(true);
        const edit = row.querySelector("button");
        const heading = dialog.querySelector("[data-media-dialog-heading]");
        const error = dialog.querySelector("[data-media-error]");
        const remove = dialog.querySelector("[data-remove-media]");
        const apply = dialog.querySelector("[data-apply-media]");
        let hasErrors = Boolean(dialog.querySelector('[aria-invalid="true"]'));
        let snapshot;
        let returnFocus;

        function updateFields() {
            const kind = asset.selectedOptions[0]?.dataset.kind;
            for (const group of dialog.querySelectorAll("[data-media-kind]")) {
                group.hidden = group.dataset.mediaKind !== kind && !group.querySelector('[aria-invalid="true"]');
            }
            error.hidden = true;
        }

        function updateRow() {
            const option = asset.selectedOptions[0];
            const title = asset.value ? option.textContent.trim() : "Media requires attention";
            const isImage = option?.dataset.kind === "image";
            const captionCount = tracks.filter(track => track.value).length;
            let summary = "Review the media fields";
            if (isImage) {
                summary = decorative.checked ? "Image · Decorative" : alt.value ? `Image · ${alt.value}` : "Image · No alternative text";
            } else if (asset.value) {
                const captions = captionCount === 1 ? "1 caption track" : `${captionCount} caption tracks`;
                summary = ["Video", speech.checked ? "Contains speech" : "", captions].filter(Boolean).join(" · ");
            }
            const thumbnail = isImage ? option.dataset.preview : poster.selectedOptions[0]?.dataset.preview;
            const image = row.querySelector("img");
            image.hidden = !thumbnail;
            if (thumbnail) image.src = thumbnail;
            else image.removeAttribute("src");
            row.querySelector("svg").classList.toggle("has-thumbnail", Boolean(thumbnail));
            row.querySelector("[data-media-title]").textContent = title;
            row.querySelector("[data-media-summary]").textContent = summary;
            edit.setAttribute("aria-label", `Edit media: ${title}`);
            row.hidden = !asset.value && !hasErrors;
        }

        function open(trigger, target) {
            snapshot = fields.map(field => field.type === "checkbox" ? field.checked : field.value);
            returnFocus = trigger;
            const adding = row.hidden;
            heading.textContent = adding ? "Add media" : "Edit media";
            apply.textContent = adding ? "Add to demo" : "Apply changes";
            remove.hidden = adding;
            updateFields();
            dialog.showModal();
            (target || dialog.querySelector(".workspace-picker-open") || asset).focus();
        }

        function clearErrors() {
            hasErrors = false;
            for (const field of dialog.querySelectorAll('[aria-invalid="true"]')) field.removeAttribute("aria-invalid");
            for (const list of dialog.querySelectorAll(".errorlist")) list.remove();
        }

        asset.addEventListener("change", updateFields);
        edit.addEventListener("click", () => open(edit));
        dialog.querySelector("[data-cancel-media]").addEventListener("click", () => dialog.close("cancel"));
        dialog.addEventListener("cancel", event => {
            event.preventDefault();
            dialog.close("cancel");
        });
        dialog.addEventListener("keydown", event => {
            if (event.key === "Enter" && event.target.matches('input[type="text"]')) {
                event.preventDefault();
                apply.click();
            }
        });
        apply.addEventListener("click", () => {
            if (!asset.value) {
                error.hidden = false;
                (dialog.querySelector(".workspace-picker-open") || asset).focus();
                return;
            }
            clearErrors();
            dialog.close("apply");
        });
        remove.addEventListener("click", () => {
            for (const field of fields) {
                if (field.type === "checkbox") field.checked = false;
                else field.value = "";
                field.dispatchEvent(new Event("change"));
            }
            clearErrors();
            dialog.close("apply");
        });
        dialog.addEventListener("close", () => {
            if (dialog.returnValue === "cancel") {
                fields.forEach((field, index) => {
                    if (field.type === "checkbox") field.checked = snapshot[index];
                    else field.value = snapshot[index];
                    field.dispatchEvent(new Event("change"));
                });
            }
            updateRow();
            updateListState();
            asset.dispatchEvent(new Event("change", { bubbles: true }));
            if (!row.hidden && (returnFocus === add || returnFocus === edit)) edit.focus();
            else if (returnFocus !== edit && returnFocus?.isConnected && !returnFocus.hidden) returnFocus.focus();
            else add.focus();
        });

        list.append(row);
        updateRow();
        const slot = { dialog, row, open };
        slots.push(slot);
        return slot;
    }

    function newSlot() {
        const dialog = demoMedia.querySelector("[data-media-new]").content.firstElementChild.cloneNode(true);
        for (const element of dialog.querySelectorAll("[id], [for], [name]")) {
            for (const attr of ["id", "for", "name"]) {
                if (element.hasAttribute(attr)) {
                    element.setAttribute(attr, element.getAttribute(attr).replace("_slot_", slots.length));
                }
            }
        }
        dialog.setAttribute("aria-labelledby", dialog.querySelector("[data-media-dialog-heading]").id);
        const existing = slots[0]?.dialog.querySelectorAll("select[data-picker]");
        dialogs.append(dialog);
        dialog.querySelectorAll("select[data-picker]").forEach((field, index) => {
            // Copy the current choices so files uploaded in another slot are available here.
            if (existing) {
                field.replaceChildren(...Array.from(existing[index].options, option => option.cloneNode(true)));
                field.value = "";
            }
            picker.dispatchEvent(new CustomEvent("workspace:register-media-field", { detail: field }));
        });
        return registerDialog(dialog);
    }

    dialogs.querySelectorAll("[data-media-dialog]").forEach(registerDialog);
    add.addEventListener("click", () => {
        const slot = slots.find(item => item.row.hidden) || (slots.length < limit ? newSlot() : null);
        slot?.open(add);
    });
    document.querySelector("[data-form-errors]")?.addEventListener("click", event => {
        const link = event.target.closest('a[href^="#"]');
        const field = link && document.getElementById(link.hash.slice(1));
        const slot = field && slots.find(item => item.dialog.contains(field));
        if (slot) {
            event.preventDefault();
            slot.open(link, field);
        }
    });
    updateListState();
}


const previewOpener = document.querySelector("[data-demo-preview]");
const previewDialog = document.querySelector("#demo-preview-dialog");
if (previewOpener && previewDialog?.showModal) {
    const menu = previewOpener.closest("details");
    previewOpener.addEventListener("click", () => {
        menu.open = false;
        previewDialog.showModal();
    });
    previewDialog.addEventListener("close", () => menu.querySelector("summary").focus());
}
