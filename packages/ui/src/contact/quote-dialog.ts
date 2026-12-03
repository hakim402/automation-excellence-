import type { Locale, ServiceCard, CapabilityCard } from "@automation-excellence/api-contract/content";
import type { contactCopy } from "./copy";
import { countryCodes } from "./countries";

type Service = Pick<ServiceCard, "serviceKey" | "title" | "path">;
type Capability = Pick<CapabilityCard, "capabilityRef" | "title" | "path">;
type Field = HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;

export function setupQuote(dialog: HTMLDialogElement) {
  const locale = document.documentElement.lang as Locale;
  const path = `/${locale}/contact/`;
  const t: typeof contactCopy.en = JSON.parse(dialog.dataset.copy!);
  const label = dialog.dataset.label!;
  const form = dialog.querySelector<HTMLFormElement>("form")!;
  const field = (name: string) => form.elements.namedItem(name) as Field | null;
  const value = (name: string) => field(name)?.value.trim() || null;
  const service = field("serviceKey") as HTMLSelectElement;
  const capability = field("capabilityRef") as HTMLSelectElement;
  const capRow = form.querySelector<HTMLElement>("[data-capability]")!;
  const heading = form.querySelector<HTMLHeadingElement>("h2")!;
  const button = form.querySelector<HTMLButtonElement>('[type="submit"]')!;
  const status = form.querySelector<HTMLElement>("[data-status]")!;
  const result = form.querySelector<HTMLElement>("[data-result]")!;
  const retry = form.querySelector<HTMLButtonElement>("[data-retry]")!;
  const confirm = dialog.querySelector<HTMLElement>("[data-confirm]")!;
  let services: Service[] | undefined;
  const capabilities = new Map<string, Capability[]>();
  let invocation = 0;
  let opener: HTMLElement | null = null;
  let source = path;
  let desired = new URLSearchParams();
  let lastAttempt: { body: string; id: string } | undefined;
  let sending = false;
  let waitUntil = 0;

  function notice(el: HTMLElement, message = "") {
    el.textContent = message;
    el.hidden = !message;
  }
  function setError(name: string, message: string) {
    const el = form.querySelector<HTMLElement>(`[data-error="${name}"]`);
    if (el) el.textContent = message;
    const input = name === "location" ? field("countryCode") || field("province") : field(name);
    if (input) {
      if (message) input.setAttribute("aria-invalid", "true");
      else input.removeAttribute("aria-invalid");
    }
    return input;
  }
  function clearErrors() {
    for (const el of form.querySelectorAll<HTMLElement>("[data-error]")) setError(el.dataset.error!, "");
    notice(result);
  }
  function updateHeading() {
    const selected = capability.value ? capability : service;
    heading.textContent = selected.value ? t.quoteFor.replace("{title}", selected.selectedOptions[0].text) : label;
  }
  function fill(select: HTMLSelectElement, options: HTMLOptionElement[], selected: string | null) {
    select.replaceChildren(new Option(t.select, ""), ...options);
    if (selected && options.some(o => o.value === selected)) select.value = selected;
  }
  function countries() {
    const country = field("countryCode") as HTMLSelectElement | null;
    if (!country || country.length > 1) return;
    const names = new Intl.DisplayNames([locale], { type:"region" });
    const options = countryCodes.split(" ").map(code => new Option(names.of(code) ?? code, code));
    fill(country, options.sort((a,b) => a.text.localeCompare(b.text, locale)), null);
  }
  async function getOptions<T>(servicePath?: string): Promise<T> {
    const url = new URL(path + "options/", location.origin);
    if (servicePath) url.searchParams.set("path", servicePath);
    const response = await fetch(url, { signal: AbortSignal.timeout(30000) });
    if (!response.ok) throw Error("Options unavailable");
    return response.json();
  }
  // A slow response from a previous choice must never replace the current one.
  async function loadSelection(keepSource = false) {
    const generation = ++invocation;
    const serviceKey = desired.get("service");
    const cap = desired.get("capability");
    button.disabled = true;
    service.disabled = true;
    capability.disabled = true;
    retry.hidden = true;
    notice(status, t.loading);
    try {
      const items = services ?? await getOptions<Service[]>();
      if (generation !== invocation) return;
      services = items;
      fill(service, items.map(s => new Option(s.title, s.serviceKey)), serviceKey);
      fill(capability, [], null);
      capRow.hidden = true;
      const selected = items.find(s => s.serviceKey === service.value);
      if (!cap) updateHeading();
      const children = selected ? capabilities.get(selected.path) ?? await getOptions<Capability[]>(selected.path) : [];
      if (generation !== invocation) return;
      if (selected) capabilities.set(selected.path, children);
      fill(capability, children.map(c => new Option(c.title, c.capabilityRef)), cap);
      capRow.hidden = !children.length;
      capability.disabled = !children.length;
      const from = desired.get("from");
      const validSource = !from || from === dialog.dataset.source || items.some(s => s.path === from) || children.some(c => c.path === from);
      if (!keepSource) source = validSource ? from || dialog.dataset.source! : path;
      notice(status, (serviceKey && !service.value) || (cap && !capability.value) || !validSource ? t.stale : "");
      updateHeading();
      button.disabled = false;
    } catch {
      if (generation !== invocation) return;
      retry.hidden = false;
      notice(status, t.failed);
    } finally {
      if (generation === invocation) service.disabled = false;
    }
  }
  function open(trigger: HTMLElement | null, url: URL) {
    opener = trigger?.closest("#site-mobile-panel") ? document.querySelector('[aria-controls="site-mobile-panel"]') : trigger;
    desired = new URLSearchParams(url.search);
    if (trigger) desired.set("from", dialog.dataset.source!);
    if (!confirm.hidden) {
      form.reset();
      lastAttempt = undefined;
    }
    form.hidden = false;
    confirm.hidden = true;
    clearErrors();
    dialog.setAttribute("aria-labelledby", heading.id);
    countries();
    const contextTitle = trigger?.dataset.quoteTitle || (desired.has("service") ? dialog.dataset.detailTitle : undefined);
    heading.textContent = contextTitle ? t.quoteFor.replace("{title}", contextTitle) : label;
    dialog.showModal();
    dialog.scrollTop = 0;
    heading.focus();
    void loadSelection();
  }

  for (const trigger of document.querySelectorAll<HTMLAnchorElement>("a[href]")) {
    const url = new URL(trigger.href);
    if (url.origin !== location.origin || url.pathname !== path) continue;
    const isQuote = trigger.hasAttribute("data-quote-trigger") || url.searchParams.has("service") ||
      url.hash === "#quote" || url.hash === "#quote-form" || trigger.textContent?.trim() === label;
    if (!isQuote) continue;
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.setAttribute("aria-controls", dialog.id);
    trigger.addEventListener("click", event => {
      if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      open(trigger, url);
    });
  }
  for (const close of dialog.querySelectorAll("[data-close]")) close.addEventListener("click", () => { if (!sending) dialog.close(); });
  dialog.addEventListener("cancel", e => { if (sending) e.preventDefault(); });
  dialog.addEventListener("click", e => {
    if (sending || e.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) dialog.close();
  });
  dialog.addEventListener("close", () => {
    invocation++;
    (opener ?? document.querySelector<HTMLElement>("#main-content"))?.focus();
  });
  service.addEventListener("change", () => {
    desired.set("service", service.value);
    desired.delete("capability");
    desired.delete("from");
    void loadSelection(true);
  });
  capability.addEventListener("change", updateHeading);
  form.addEventListener("input", event => {
    const target = event.target;
    if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target instanceof HTMLSelectElement) {
      setError(["countryCode", "province", "city"].includes(target.name) ? "location" : target.name, "");
    }
  });
  retry.addEventListener("click", () => { services = undefined; void loadSelection(); });

  form.addEventListener("submit", async e => {
    e.preventDefault();
    if (sending || button.disabled) return;
    clearErrors();
    if (Date.now() < waitUntil) return notice(result, t.wait);
    let first: Field | null = null;
    for (const input of Array.from(form.elements)) {
      if (!(input instanceof HTMLSelectElement || input instanceof HTMLInputElement || input instanceof HTMLTextAreaElement)) continue;
      const missingLocation = input.name === "province" && !value("province") && !value("city");
      if (!missingLocation && input.validity.valid && (!input.required || input.value.trim())) continue;
      const key = ["countryCode","province"].includes(input.name) ? "location" : input.name;
      setError(key, missingLocation ? t.locationHelp : t.invalid);
      first ??= input;
    }
    if (first) return first.focus();
    const data = {
      locale, sourcePath: source, serviceKey: value("serviceKey"), capabilityRef: value("capabilityRef"),
      name: value("name"), email: value("email"), company: value("company"), phone: value("phone"), description: value("description"),
      location: field("countryCode") ? { countryCode: value("countryCode") } : { province: value("province"), city: value("city") }
    };
    const body = JSON.stringify(data);
    if (lastAttempt?.body !== body) lastAttempt = { body, id: crypto.randomUUID() };
    sending = true;
    button.disabled = true;
    for (const group of form.querySelectorAll("fieldset")) group.disabled = true;
    notice(result, t.sending);
    try {
      const response = await fetch(path + "submit/", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({ ...data, submissionId:lastAttempt.id }), signal:AbortSignal.timeout(35000)
      });
      if (response.ok && (await response.json()).status === "received") {
        form.hidden = true;
        confirm.hidden = false;
        dialog.setAttribute("aria-labelledby","quote-received");
        confirm.querySelector("h2")!.focus();
      } else if (response.status === 422) {
        const fields = (await response.json()).fields ?? {};
        for (const key of Object.keys(fields)) setError(key, ["sourcePath","serviceKey","capabilityRef"].includes(key) ? t.stale : t.invalid);
        if ("sourcePath" in fields || "serviceKey" in fields || "capabilityRef" in fields) {
          desired = new URLSearchParams({ from: path });
          services = undefined;
          capabilities.clear();
          await loadSelection();
          notice(result,t.stale);
        } else notice(result,t.invalid);
      } else if (response.status === 429) {
        waitUntil = Date.now() + 1000 * (Number(response.headers.get("Retry-After")) || 60);
        notice(result,t.wait);
      } else if (response.status === 409) {
        lastAttempt = undefined;
        notice(result,t.conflict);
      } else notice(result,response.status === 413 ? t.large : t.failed);
    } catch {
      notice(result,t.failed);
    } finally {
      sending = false;
      for (const group of form.querySelectorAll("fieldset")) group.disabled = false;
      button.disabled = !retry.hidden;
    }
  });
  if (location.pathname === path && (location.hash === "#quote" || location.hash === "#quote-form" || location.search.includes("service="))) open(null, new URL(location.href));
}
