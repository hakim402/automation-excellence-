const accountTabList = document.querySelector("[data-account-tabs]");

if (accountTabList) {
    const tabs = Array.from(accountTabList.querySelectorAll("a"));
    const panels = tabs.map((tab) => document.getElementById(tab.hash.slice(1)));
    accountTabList.setAttribute("role", "tablist");

    function selectAccountTab(index, { focus = false, updateLocation = false } = {}) {
        for (const [position, tab] of tabs.entries()) {
            const selected = index === position;
            tab.setAttribute("aria-selected", String(selected));
            tab.tabIndex = selected ? 0 : -1;
            if (selected) tab.setAttribute("aria-current", "page");
            else tab.removeAttribute("aria-current");
            panels[position].hidden = !selected;
        }
        if (focus) tabs[index].focus();
        if (updateLocation && location.hash !== tabs[index].hash) {
            history.pushState(null, "", tabs[index].hash);
        }
    }

    for (const [index, tab] of tabs.entries()) {
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-controls", panels[index].id);
        panels[index].setAttribute("role", "tabpanel");
        panels[index].setAttribute("aria-labelledby", tab.id);
        tab.addEventListener("click", (event) => {
            event.preventDefault();
            selectAccountTab(index, { updateLocation: true });
        });
        tab.addEventListener("keydown", (event) => {
            let next;
            if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
            else if (event.key === "ArrowLeft") next = (index + tabs.length - 1) % tabs.length;
            else if (event.key === "Home") next = 0;
            else if (event.key === "End") next = tabs.length - 1;
            else return;
            event.preventDefault();
            selectAccountTab(next, { focus: true, updateLocation: true });
        });
    }

    const locationTab = () => Math.max(0, tabs.findIndex((tab) => tab.hash === location.hash));
    const errorTab = panels.findIndex((panel) => panel.querySelector("[data-form-errors]"));
    selectAccountTab(errorTab < 0 ? locationTab() : errorTab);
    if (errorTab >= 0) {
        window.addEventListener("load", () => panels[errorTab].querySelector("[data-form-errors]").focus(), { once: true });
    }
    window.addEventListener("hashchange", () => selectAccountTab(locationTab()));
}
