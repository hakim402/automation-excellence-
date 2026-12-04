const menus = document.querySelector("[data-settings-menus]");
const editor = menus.closest("form");
const dialog = document.getElementById("settings-link-dialog");
const form = dialog.querySelector("form");
const title = dialog.querySelector("h2");
const labelField = form.elements.label;
const search = form.elements.search;
const destination = form.elements.page;
const destinationStatus = dialog.querySelector("#settings-link-status");
const destinations = JSON.parse(document.getElementById("settings-navigation-pages").textContent);
const pages = new Map(destinations.map((page) => [page.id, page]));
const announcement = menus.querySelector("[data-menu-announcement]");
const rowTemplate = document.getElementById("settings-navigation-row");
const limit = Number(menus.dataset.menuLimit);
let editing;

const menuStates = new Map();
for (const panel of menus.querySelectorAll("[data-settings-menu]")) {
    const field = editor.elements[panel.dataset.settingsMenu];
    let links;
    try {
        const saved = JSON.parse(field.value);
        links = Array.isArray(saved) ? saved.filter((link) => link && typeof link.label === "string" &&
            Number.isSafeInteger(link.pageId)) : [];
    } catch {
        links = [];
    }
    menuStates.set(panel.dataset.settingsMenu, {
        field, links, rows: panel.querySelector("[data-menu-rows]"), empty: panel.querySelector("[data-menu-empty]"),
        add: panel.querySelector("[data-add-link]"),
    });
}
const footer = menuStates.get("footer_links");

const describe = (page) => page?.live
    ? (page.status === "Draft" ? "Live, with a draft" : "Published")
    : (page && !page.published ? "Draft page" : "Page unavailable");

function render(menu) {
    menu.rows.replaceChildren();
    menu.empty.hidden = menu.links.length > 0;
    menu.add.hidden = false;
    menu.add.disabled = menu.links.length >= limit;
    menu.links.forEach((link, index) => {
        const page = pages.get(link.pageId);
        const row = rowTemplate.content.firstElementChild.cloneNode(true);
        row.querySelector("[data-menu-label]").textContent = link.label;
        row.querySelector("[data-menu-path]").textContent = page?.path || `Page #${link.pageId}`;
        const status = row.querySelector("[data-menu-status]");
        status.textContent = describe(page);
        status.dataset.live = Boolean(page?.live);
        for (const button of row.querySelectorAll("[data-menu-action]")) {
            const action = button.dataset.menuAction;
            button.setAttribute("aria-label", `${button.getAttribute("aria-label") || button.textContent.trim()}: ${link.label}`);
            if (action === "edit") button.addEventListener("click", () => openEditor(menu, index, button));
            if (action === "remove") button.addEventListener("click", () => {
                menu.links.splice(index, 1);
                commit(menu, `Removed ${link.label}.`);
                focusRow(menu, index);
            });
            if (action === "up" || action === "down") {
                const target = index + (action === "up" ? -1 : 1);
                button.disabled = target < 0 || target >= menu.links.length;
                button.addEventListener("click", () => {
                    [menu.links[index], menu.links[target]] = [menu.links[target], link];
                    commit(menu, `Moved ${link.label} to position ${target + 1}.`);
                    focusRow(menu, target, action);
                });
            }
            if (action === "copy") {
                button.hidden = menu === footer || !page || footer.links.some((item) => item.pageId === link.pageId);
                button.disabled = footer.links.length >= limit;
                button.addEventListener("click", () => {
                    footer.links.push({ ...link });
                    commit(footer, `Copied ${link.label} to the footer.`);
                    focusRow(menu, index);
                });
            }
        }
        menu.rows.append(row);
    });
}

function focusRow(menu, index, action = "edit") {
    const row = menu.rows.children[Math.min(index, menu.links.length - 1)];
    (row?.querySelector(`[data-menu-action="${action}"]:not(:disabled)`) ||
        row?.querySelector("[data-menu-action=edit]") || menu.add).focus();
}

function commit(menu, message) {
    menu.field.value = JSON.stringify(menu.links);
    menu.field.dispatchEvent(new Event("change", { bubbles: true }));
    for (const state of menuStates.values()) render(state);
    announcement.textContent = message;
}

function filterDestinations(selected) {
    const term = search.value.trim().toLowerCase();
    destination.replaceChildren(new Option("Choose a page", ""));
    for (const page of destinations) {
        if (String(page.id) !== selected && !`${page.title} ${page.path}`.toLowerCase().includes(term)) continue;
        const option = new Option(`${page.title} · ${page.path} · ${describe(page)}`, page.id);
        option.disabled = editing.menu.links.some((link, index) => link.pageId === page.id && index !== editing.index) &&
            page.id !== editing.originalPage;
        destination.add(option);
    }
    destination.value = selected;
    destinationStatus.textContent = destination.value && !pages.get(Number(destination.value))?.live
        ? "This link appears on the website when its destination is publicly available." : "";
}

function openEditor(menu, index, trigger) {
    const link = menu.links[index];
    editing = { menu, index, trigger, originalPage: link?.pageId };
    title.textContent = link ? "Edit link" : "Add link";
    labelField.value = link?.label || "";
    labelField.setCustomValidity("");
    search.value = "";
    filterDestinations(link ? String(link.pageId) : "");
    dialog.showModal();
}

for (const menu of menuStates.values()) {
    render(menu);
    menu.add.addEventListener("click", () => openEditor(menu, menu.links.length, menu.add));
}
search.addEventListener("input", () => filterDestinations(destination.value));
destination.addEventListener("change", () => filterDestinations(destination.value));
labelField.addEventListener("input", () => labelField.setCustomValidity(""));
dialog.querySelector("[data-cancel-link]").addEventListener("click", () => dialog.close());
dialog.addEventListener("close", () => {
    if (editing.trigger.isConnected) editing.trigger.focus();
    else focusRow(editing.menu, editing.index);
});
form.addEventListener("submit", (event) => {
    event.preventDefault();
    const label = labelField.value.trim();
    if (!label) {
        labelField.setCustomValidity("Enter a link label.");
        labelField.reportValidity();
        return;
    }
    editing.menu.links[editing.index] = { label, pageId: Number(destination.value) };
    commit(editing.menu, `Applied ${label}.`);
    dialog.close();
});
