const input = document.querySelector("[data-draftail-input]");
const linkDialog = document.querySelector("[data-rich-text-link]");

if (input && linkDialog) {
    class WorkspaceLinkSource extends window.draftail.LinkModalWorkflowSource {
        componentDidMount() {
            const form = linkDialog.querySelector("form");
            const page = form.elements.namedItem("page");
            const url = form.elements.namedItem("url");
            const existing = this.props.entity?.getData();
            const listeners = new AbortController();
            this.listeners = listeners;
            this.workflow = { close: () => {
                listeners.abort();
                linkDialog.close();
            } };
            const options = { signal: listeners.signal };

            page.value = existing?.id ? String(existing.id) : "";
            url.value = existing?.id ? "" : existing?.url || "";
            url.setCustomValidity("");
            page.addEventListener("change", () => {
                if (page.value) url.value = "";
                url.setCustomValidity("");
            }, options);
            url.addEventListener("input", () => {
                if (url.value) page.value = "";
                url.setCustomValidity("");
            }, options);
            linkDialog.addEventListener("close", () => this.props.onClose(), options);
            form.addEventListener("submit", (event) => {
                if (event.submitter?.value === "cancel") return;
                event.preventDefault();
                if (page.value) {
                    const selected = page.selectedOptions[0];
                    this.onChosen({ id: Number(page.value), url: selected.dataset.path, title: selected.textContent });
                    return;
                }
                const address = url.value.trim();
                if (!/^(?:https?:\/\/[^\s]+|mailto:[^\s]+|tel:[+0-9().-]+|\/(?!\/)[^\s]*|#[^\s]+)$/i.test(address)) {
                    url.setCustomValidity("Choose a page or enter a valid link.");
                    url.reportValidity();
                    return;
                }
                this.onChosen({ url: address });
            }, options);
            linkDialog.showModal();
            (page.value ? page : url).focus();
        }

        componentWillUnmount() {
            this.listeners?.abort();
            if (linkDialog.open) linkDialog.close();
        }
    }

    try {
        const toolbarPreference = "wagtail:draftail-toolbar";
        if (!localStorage.getItem(toolbarPreference)) localStorage.setItem(toolbarPreference, "sticky");
    } catch {
        // The toolbar can still use Wagtail's default if browser storage is unavailable.
    }
    const options = JSON.parse(input.dataset.wInitDetailValue);
    if (document.querySelector("[data-publish-on-edit]")) {
        options.onSave = (content) => {
            const value = JSON.stringify(content);
            if (value === input.value) return;
            input.rawContentState = content;
            input.value = value;
            input.dispatchEvent(new Event("change", { bubbles: true }));
        };
    }
    const linkType = options.entityTypes.find((entity) => entity.type === "LINK");
    if (linkType) linkType.source = WorkspaceLinkSource;
    options.textDirectionality = input.dataset.copyDirection.toUpperCase();
    window.draftail.initEditor(`#${input.id}`, options);
    if (input.hasAttribute("data-capability-description")) {
        // Apply the workspace layout after Draftail registers its toolbar listener.
        requestAnimationFrame(() => document.dispatchEvent(
            new CustomEvent("draftail:toolbar", { detail: { toolbar: "sticky" } }),
        ));
    }
    // Capture Draftail’s serialized initial value before admin.js snapshots the form.
    if (options.onSave) input.draftailEditor?.saveState();
    input.form.addEventListener("submit", () => input.draftailEditor?.saveState());

    const editable = document.querySelector('[data-field-name="body"] [contenteditable="true"]');
    if (editable) {
        editable.lang = input.lang;
        editable.dir = input.dataset.copyDirection;
        const label = document.querySelector(`label[for="${input.id}"]`);
        if (label) {
            label.id = `${input.id}-label`;
            editable.setAttribute("aria-labelledby", label.id);
            label.addEventListener("click", (event) => {
                event.preventDefault();
                editable.focus();
            });
        }
        if (input.hasAttribute("aria-invalid")) editable.setAttribute("aria-invalid", "true");
        const descriptions = [editable.getAttribute("aria-describedby"), input.getAttribute("aria-describedby")].filter(Boolean);
        if (descriptions.length) editable.setAttribute("aria-describedby", descriptions.join(" "));
        for (const link of document.querySelectorAll(`[data-form-errors] a[href="#${input.id}"]`)) {
            link.addEventListener("click", (event) => {
                event.preventDefault();
                editable.focus();
            });
        }
    }
}
