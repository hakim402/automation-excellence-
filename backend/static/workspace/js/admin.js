document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.matches("[data-pending]")) return;
    if (form.getAttribute("aria-busy") === "true") {
        event.preventDefault();
        return;
    }
    const status = form.querySelector(".pending");
    if (status) status.hidden = false;
    form.setAttribute("aria-busy", "true");
    if (event.submitter instanceof HTMLButtonElement) {
        // Keep the submitter's name and value in the submitted form data.
        setTimeout(() => { event.submitter.disabled = true; }, 0);
    }
});

window.addEventListener("pageshow", () => {
    for (const form of document.querySelectorAll("form[data-pending]")) {
        form.removeAttribute("aria-busy");
        const status = form.querySelector(".pending");
        if (status) status.hidden = true;
        for (const control of form.elements) {
            if (control instanceof HTMLButtonElement && control.type === "submit") control.disabled = false;
        }
    }
});

const navToggle = document.querySelector(".workspace-nav-toggle");
const navDrawer = document.getElementById("workspace-navigation-drawer");
const sidebar = document.querySelector(".workspace-sidebar");

if (navToggle && navDrawer?.showModal && sidebar) {
    const grid = sidebar.parentElement;
    const mobile = window.matchMedia("(max-width: 48rem)");
    grid.dataset.mobileNavigation = "";
    navToggle.hidden = false;

    navToggle.addEventListener("click", () => {
        navDrawer.append(sidebar);
        navDrawer.showModal();
        navToggle.setAttribute("aria-expanded", "true");
    });
    navDrawer.querySelector(".workspace-drawer-close").addEventListener("click", () => navDrawer.close());
    navDrawer.addEventListener("click", (event) => {
        if (event.target === navDrawer) navDrawer.close();
    });
    navDrawer.addEventListener("close", () => {
        grid.insertBefore(sidebar, navDrawer);
        navToggle.setAttribute("aria-expanded", "false");
        if (mobile.matches) navToggle.focus();
        else (sidebar.querySelector('[aria-current="page"]') || sidebar.querySelector(".workspace-nav a"))?.focus();
    });
    mobile.addEventListener("change", () => {
        if (!mobile.matches && navDrawer.open) navDrawer.close();
    });
    window.addEventListener("pageshow", (event) => {
        if (event.persisted && navDrawer.open) navDrawer.close();
    });
}

const pageFilters = document.querySelector("[data-list-filters]");
if (pageFilters) {
    pageFilters.addEventListener("change", (event) => {
        if (!(event.target instanceof HTMLSelectElement) && !event.target.matches('input[type="checkbox"]')) return;
        const locale = pageFilters.elements.namedItem("locale");
        if (event.target.name === "brand" && locale) locale.value = "";
        pageFilters.requestSubmit();
    });
}

const pageType = document.querySelector(".workspace-form [data-page-type]");
if (pageType) {
    const form = pageType.form;
    const parent = form.querySelector("[data-page-parent]");
    const translation = form.querySelector("[data-page-translation]");
    const service = form.elements.namedItem("service_key");
    const conditionalFields = form.querySelectorAll("[data-page-types]");
    const lockedFields = new Set(Array.from(conditionalFields).filter((field) => field.disabled));
    const parentOptions = Array.from(parent.options);
    const translationOptions = translation ? Array.from(translation.options) : [];
    const serviceOptions = Array.from(service.options);

    const filterOptions = (select, options, predicate) => {
        const previous = select.value;
        const visible = options.filter((option) => !option.value || predicate(option));
        select.replaceChildren(...visible);
        if (visible.some((option) => option.value === previous)) select.value = previous;
        else select.selectedIndex = 0;
    };

    const updatePageFields = () => {
        for (const field of conditionalFields) {
            const applicable = field.dataset.pageTypes.split(" ").includes(pageType.value);
            field.closest(".workspace-field").hidden = !applicable;
            field.disabled = lockedFields.has(field) || !applicable;
            field.required = applicable;
        }
        if (!parent.disabled) {
            filterOptions(parent, parentOptions, (option) => option.dataset.parentTypes.split(" ").includes(pageType.value));
            if (!parent.value && parent.options.length === 2) parent.selectedIndex = 1;
        }
        const selectedParent = parent.selectedOptions[0];
        const serviceKeys = selectedParent?.dataset.availableServices?.split(" ") || [];
        if (pageType.value === "service" && !service.disabled) {
            filterOptions(service, serviceOptions, (option) => !parent.value || serviceKeys.includes(option.value));
        }
        if (translation) {
            const key = pageType.value === "capability" ? selectedParent?.dataset.parentService : service.value;
            filterOptions(translation, translationOptions, (option) =>
                option.dataset.sourceKind === pageType.value && option.dataset.sourceParent === parent.value &&
                (option.dataset.sourceService || "") === (["service", "capability"].includes(pageType.value) ? key || "" : "")
            );
        }
    };
    updatePageFields();
    for (const control of [pageType, parent, service]) control.addEventListener("change", updatePageFields);
    window.addEventListener("pageshow", updatePageFields);

}

for (const section of document.querySelectorAll("[data-field-section]")) {
    if (section.querySelector("[aria-invalid=true]")) section.open = true;
}
const routeDialog = document.querySelector("dialog[data-workspace-dialog]");
if (routeDialog?.showModal) {
    routeDialog.open = false;
    routeDialog.showModal();
    routeDialog.addEventListener("cancel", (event) => {
        const cancelLink = routeDialog.querySelector(".workspace-form-actions a");
        if (cancelLink) {
            event.preventDefault();
            window.location.assign(cancelLink.href);
        }
    });
}
document.querySelector("[data-form-errors]")?.focus();

for (const trigger of document.querySelectorAll("[data-move-form]")) {
    const dialog = document.getElementById(trigger.dataset.dialogId);
    const form = document.getElementById(trigger.dataset.moveForm);
    if (!dialog?.showModal || !form) continue;
    const container = form.parentElement;
    trigger.addEventListener("click", (event) => {
        event.preventDefault();
        dialog.querySelector("[data-form-destination]").append(form);
        dialog.showModal();
    });
    dialog.querySelector("[data-close-moved-form]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => {
        container.append(form);
        trigger.focus();
    });
}

for (const actions of document.querySelectorAll(".page-actions")) {
    actions.addEventListener("toggle", () => {
        if (!actions.open) return;
        const trigger = actions.querySelector("summary").getBoundingClientRect();
        const height = actions.querySelector(".workspace-popover-panel").offsetHeight + 8;
        actions.toggleAttribute("data-opens-up", innerHeight - trigger.bottom < height && trigger.top >= height);
    });
    actions.addEventListener("focusout", (event) => {
        if (event.relatedTarget && !actions.contains(event.relatedTarget)) actions.open = false;
    });
}

const accountPopover = document.querySelector("[data-account-popover]");
accountPopover?.addEventListener("focusout", (event) => {
    if (event.relatedTarget && !accountPopover.contains(event.relatedTarget)) {
        accountPopover.open = false;
    }
});

document.addEventListener("click", (event) => {
    for (const popover of document.querySelectorAll("[data-workspace-popover][open]")) {
        if (!popover.contains(event.target)) popover.open = false;
    }
});

document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !(event.target instanceof Element)) return;
    const popover = event.target.closest("[data-workspace-popover][open]");
    if (popover) {
        popover.open = false;
        popover.querySelector("summary").focus();
        event.preventDefault();
        return;
    }
});

const publishOnEdit = document.querySelector("[data-publish-on-edit]");
if (publishOnEdit) {
    const form = publishOnEdit.form;
    const fieldValues = () => {
        const data = new FormData(form);
        for (const menu of form.querySelectorAll("[data-settings-menu]")) {
            const name = menu.dataset.settingsMenu;
            try {
                const links = JSON.parse(data.get(name));
                if (Array.isArray(links)) data.set(name, JSON.stringify(links.map(({ label, pageId }) => ({ label, pageId }))));
            } catch {
                // Leave invalid form data intact so submitting can surface the validation error.
            }
        }
        for (const slot of form.querySelectorAll("[data-media-dialog]")) {
            const asset = slot.querySelector("select");
            if (asset.value) continue;
            for (const field of slot.querySelectorAll("[name]")) data.delete(field.name);
        }
        return new URLSearchParams(data).toString();
    };
    const original = fieldValues();
    const updatePublish = () => { publishOnEdit.hidden = fieldValues() === original; };
    form.addEventListener("input", updatePublish);
    form.addEventListener("change", updatePublish);
    window.addEventListener("pageshow", updatePublish);
}

for (const thumbnail of document.querySelectorAll("[data-record-thumbnail]")) {
    const showThumbnail = () => thumbnail.toggleAttribute("data-thumbnail-ready", thumbnail.naturalWidth > 0);
    if (thumbnail.complete) showThumbnail();
    else thumbnail.addEventListener("load", showThumbnail, { once: true });
}
