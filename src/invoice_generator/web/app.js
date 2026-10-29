// Invoice editor: keeps the invoice in local storage, binds the form to it and renders a live
// preview by posting the whole invoice to the server (which returns Typst-rendered pages).

const STORAGE_KEY = "invoice-generator.invoice.v1";
const PREVIEW_DEBOUNCE_MS = 250;
const ZOOM_STEPS = [0.6, 0.75, 0.9, 1, 1.15, 1.3, 1.5];
const MAX_LOGO_BYTES = 2 * 1024 * 1024;

const TAX_PRESETS = {
  gst18: [{ label: "CGST", rate: "9" }, { label: "SGST", rate: "9" }],
  igst18: [{ label: "IGST", rate: "18" }],
  vat20: [{ label: "VAT", rate: "20" }],
  sales: [{ label: "Sales tax", rate: "8.25" }],
};

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

let invoice = null;
let templates = [];
let zoomIndex = 3;
let previewTimer = null;
let saveTimer = null;
let previewController = null;
let lastLineAmounts = {};

// ------------------------------------------------------------------ helpers

function uid() {
  return (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2)).slice(0, 8);
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function isoDate(date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
}

function addDays(iso, days) {
  const base = iso ? new Date(`${iso}T00:00:00`) : new Date();
  base.setDate(base.getDate() + days);
  return isoDate(base);
}

function getPath(obj, path) {
  return path.split(".").reduce((acc, key) => (acc == null ? undefined : acc[key]), obj);
}

function setPath(obj, path, value) {
  const keys = path.split(".");
  let target = obj;
  for (const key of keys.slice(0, -1)) {
    if (target[key] == null) target[key] = {};
    target = target[key];
  }
  target[keys.at(-1)] = value;
}

function incrementNumber(number) {
  const match = /^(.*?)(\d+)(\D*)$/.exec(number || "");
  if (!match) return number;
  const [, prefix, digits, suffix] = match;
  return prefix + String(Number(digits) + 1).padStart(digits.length, "0") + suffix;
}

function blankItem(taxIds = []) {
  return {
    id: uid(), kind: "item", name: "", description: "", code: "", quantity: "1", unit: "",
    unit_price: "", discount_type: "none", discount_value: "", tax_ids: [...taxIds], show_subtotal: true,
  };
}

function defaultInvoice() {
  const today = isoDate(new Date());
  return {
    title: "Invoice", number: "INV-0001", issue_date: today, due_date: addDays(today, 15), reference: "",
    currency: "USD", locale: "en_US",
    seller: { name: "", secondary_name: "", address: "", email: "", phone: "", website: "", tax_ids: [] },
    buyer: { name: "", secondary_name: "", address: "", email: "", phone: "", website: "", tax_ids: [] },
    logo: null, taxes: [], items: [blankItem()], prices_include_tax: false, tax_rounding: "per_rate_total",
    rounding_mode: "half_up", discount_type: "none", discount_value: "", cash_rounding: "", amount_paid: "",
    notes: "Thank you for your business.", terms: "", payment_details: [], upi_id: "", payment_link: "",
    signatory_name: "", signatory_title: "", footer: "", stamp: "",
    style: { template_id: "meridian", accent: "", font_pairing: "", logo_size: "m", density: "comfortable",
      paper: "a4", date_style: "medium", currency_display: "symbol", options: {} },
  };
}

function normalise(data) {
  const base = defaultInvoice();
  const merged = { ...base, ...data };
  merged.seller = { ...base.seller, ...(data.seller || {}) };
  merged.buyer = { ...base.buyer, ...(data.buyer || {}) };
  merged.style = { ...base.style, ...(data.style || {}), options: { ...(data.style?.options || {}) } };
  merged.items = (data.items || []).map((item) => ({ ...blankItem(), ...item, id: item.id || uid() }));
  merged.taxes = (data.taxes || []).map((tax) => ({ id: tax.id || uid(), label: tax.label ?? "", rate: tax.rate ?? "" }));
  for (const key of ["discount_value", "amount_paid", "cash_rounding"]) {
    if (merged[key] === "0") merged[key] = "";
  }
  return merged;
}

// ------------------------------------------------------------------ persistence

function loadStored() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? normalise(JSON.parse(raw)) : null;
  } catch {
    return null;
  }
}

function saveSoon() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(invoice));
      $("#status").textContent = "Saved in this browser";
    } catch {
      $("#status").textContent = "Could not save (storage full or blocked)";
    }
  }, 400);
}

function changed({ items = false, taxes = false, style = false } = {}) {
  if (taxes) renderTaxes();
  if (items || taxes) renderItems();
  if (style) renderStyle();
  $("#status").textContent = "Saving…";
  saveSoon();
  schedulePreview();
}

// ------------------------------------------------------------------ binding simple fields

function fillFields() {
  for (const el of $$("[data-path]")) {
    const value = getPath(invoice, el.dataset.path);
    if (el.type === "checkbox") el.checked = Boolean(value);
    else el.value = value ?? "";
  }
  renderKvLists();
  renderLogo();
  renderTaxes();
  renderItems();
  renderStyle();
}

document.addEventListener("input", (event) => {
  const el = event.target;
  if (!el.dataset || !el.dataset.path) return;
  let value = el.type === "checkbox" ? el.checked : el.value;
  if (el.dataset.path === "currency") value = value.toUpperCase();
  setPath(invoice, el.dataset.path, value);
  const path = el.dataset.path;
  changed({
    taxes: false,
    items: path.startsWith("taxes.") && path.endsWith(".label"),
  });
  if (path.startsWith("taxes.")) refreshTaxChipLabels();
});

// ------------------------------------------------------------------ key/value lists (tax IDs, payment details)

function renderKvLists() {
  for (const container of $$("[data-list]")) {
    const path = container.dataset.list;
    const rows = getPath(invoice, path) || [];
    container.innerHTML =
      rows
        .map(
          (row, i) => `
        <div class="kv-row">
          <input data-path="${path}.${i}.label" value="${escapeHtml(row.label)}" placeholder="${escapeHtml(container.dataset.labelPlaceholder)}" aria-label="Label">
          <input data-path="${path}.${i}.value" value="${escapeHtml(row.value)}" placeholder="Value" aria-label="Value">
          <button type="button" class="icon" data-action="kv-remove" data-list="${path}" data-index="${i}" aria-label="Remove">×</button>
        </div>`,
        )
        .join("") +
      `<div><button type="button" class="link" data-action="kv-add" data-list="${path}">+ ${escapeHtml(container.dataset.add)}</button></div>`;
  }
}

// ------------------------------------------------------------------ logo

function renderLogo() {
  const img = $("#logo-img");
  img.hidden = !invoice.logo;
  if (invoice.logo) img.src = invoice.logo;
  $("#logo-placeholder").hidden = Boolean(invoice.logo);
  $("#logo-remove").hidden = !invoice.logo;
}

$("#logo-input").addEventListener("change", (event) => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  if (file.size > MAX_LOGO_BYTES) {
    alert("Please choose an image smaller than 2 MB.");
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    invoice.logo = reader.result;
    renderLogo();
    changed();
  };
  reader.readAsDataURL(file);
});

$("#logo-remove").addEventListener("click", () => {
  invoice.logo = null;
  renderLogo();
  changed();
});

// ------------------------------------------------------------------ taxes

function taxName(tax) {
  return `${tax.label || "Tax"} ${tax.rate || 0}%`;
}

function renderTaxes() {
  const container = $("#taxes");
  if (!invoice.taxes.length) {
    container.innerHTML = `<p class="empty">No taxes yet. Add one below, then tick it on the items it applies to.</p>`;
    return;
  }
  container.innerHTML = invoice.taxes
    .map(
      (tax, i) => `
      <div class="tax-row">
        <input data-path="taxes.${i}.label" value="${escapeHtml(tax.label)}" placeholder="Name (e.g. VAT)" aria-label="Tax name">
        <span class="pct"><input data-path="taxes.${i}.rate" value="${escapeHtml(tax.rate)}" inputmode="decimal" aria-label="Rate"></span>
        <button type="button" class="icon" data-action="remove-tax" data-index="${i}" aria-label="Remove tax">×</button>
      </div>`,
    )
    .join("");
}

function refreshTaxChipLabels() {
  for (const chip of $$("[data-action='toggle-tax']")) {
    const tax = invoice.taxes.find((t) => t.id === chip.dataset.tax);
    if (tax) chip.textContent = taxName(tax);
  }
}

// ------------------------------------------------------------------ items

function renderItems() {
  const container = $("#items");
  container.innerHTML = invoice.items.map((item, i) => (item.kind === "section" ? sectionHtml(item, i) : itemHtml(item, i))).join("");
  updateLineAmounts(lastLineAmounts);
}

function toolsHtml(i) {
  return `<span class="item-tools">
      <button type="button" class="icon" data-action="move" data-index="${i}" data-dir="-1" aria-label="Move up">↑</button>
      <button type="button" class="icon" data-action="move" data-index="${i}" data-dir="1" aria-label="Move down">↓</button>
      <button type="button" class="icon" data-action="remove-item" data-index="${i}" aria-label="Remove">×</button>
    </span>`;
}

function sectionHtml(item, i) {
  return `<div class="item section">
      <div class="item-top">
        <input class="item-name" data-path="items.${i}.name" value="${escapeHtml(item.name)}" placeholder="Section title (e.g. Design work)" aria-label="Section title">
        ${toolsHtml(i)}
      </div>
      <div class="item-bottom">
        <label class="check"><input type="checkbox" data-path="items.${i}.show_subtotal" ${item.show_subtotal ? "checked" : ""}> Show section subtotal</label>
        <span class="item-amount muted" data-amount="${item.id}"></span>
      </div>
    </div>`;
}

function itemHtml(item, i) {
  const chips = invoice.taxes.length
    ? `<span class="hint">Tax</span>` +
      invoice.taxes
        .map((tax) => {
          const on = item.tax_ids.includes(tax.id);
          return `<button type="button" class="chip" aria-pressed="${on}" data-action="toggle-tax" data-index="${i}" data-tax="${tax.id}">${escapeHtml(taxName(tax))}</button>`;
        })
        .join("")
    : `<span class="hint">No tax rates defined</span>`;
  const hasExtras = item.code || item.discount_type !== "none";
  return `<div class="item">
      <div class="item-top">
        <input class="item-name" data-path="items.${i}.name" value="${escapeHtml(item.name)}" placeholder="Item or service" aria-label="Item name">
        ${toolsHtml(i)}
      </div>
      <textarea data-path="items.${i}.description" rows="${Math.max(1, Math.min(6, (item.description || "").split("\n").length))}" placeholder="Description (optional)" aria-label="Description">${escapeHtml(item.description)}</textarea>
      <div class="item-nums">
        <label>Qty<input data-path="items.${i}.quantity" value="${escapeHtml(item.quantity)}" inputmode="decimal"></label>
        <label>Unit<input data-path="items.${i}.unit" value="${escapeHtml(item.unit)}" placeholder="hr, pcs…"></label>
        <label>Price<input data-path="items.${i}.unit_price" value="${escapeHtml(item.unit_price)}" inputmode="decimal" placeholder="0.00"></label>
        <label>Discount<span class="pair">
          <select data-path="items.${i}.discount_type">
            <option value="none" ${item.discount_type === "none" ? "selected" : ""}>—</option>
            <option value="percent" ${item.discount_type === "percent" ? "selected" : ""}>%</option>
            <option value="amount" ${item.discount_type === "amount" ? "selected" : ""}>Amt</option>
          </select>
          <input data-path="items.${i}.discount_value" value="${escapeHtml(item.discount_value)}" inputmode="decimal" aria-label="Discount value">
        </span></label>
      </div>
      <details ${hasExtras ? "open" : ""}>
        <summary>Item code</summary>
        <label>SKU / HSN / SAC<input data-path="items.${i}.code" value="${escapeHtml(item.code)}"></label>
      </details>
      <div class="item-bottom">
        <span class="tax-chips">${chips}</span>
        <span class="item-amount" data-amount="${item.id}"></span>
      </div>
    </div>`;
}

function updateLineAmounts(amounts) {
  lastLineAmounts = amounts || {};
  for (const el of $$("[data-amount]")) {
    const value = lastLineAmounts[el.dataset.amount];
    el.textContent = value ? (el.classList.contains("muted") ? `Subtotal ${value}` : value) : "";
  }
}

function renderTotals(totals) {
  $("#totals").innerHTML = totals
    .map((row) => {
      const cls = row.role === "total" || row.role === "balance" ? "total" : "";
      const detail = row.detail ? ` <span class="hint">${escapeHtml(row.detail)}</span>` : "";
      return `<dt class="${cls}">${escapeHtml(row.label)}${detail}</dt><dd class="${cls}">${escapeHtml(row.value)}</dd>`;
    })
    .join("");
}

// ------------------------------------------------------------------ style tab

function currentTemplate() {
  return templates.find((t) => t.id === invoice.style.template_id) || templates[0];
}

function renderStyle() {
  if (!templates.length) return;
  const tpl = currentTemplate();
  const style = invoice.style;

  $("#templates").innerHTML = templates
    .map(
      (t) => `<button type="button" class="template" data-action="template" data-id="${t.id}" aria-pressed="${t.id === tpl.id}" title="${escapeHtml(t.description)}">
        <img src="/api/templates/${t.id}/thumbnail.png" alt="" loading="lazy"><strong>${escapeHtml(t.name)}</strong></button>`,
    )
    .join("") + `<p class="template-desc" style="grid-column: 1 / -1">${escapeHtml(tpl.description)}</p>`;

  const accent = (style.accent || tpl.defaults.accent).toUpperCase();
  const fixedAccent = tpl.allow_custom_accent === false;
  $("#swatches").closest(".card").hidden = fixedAccent;
  $("#swatches").innerHTML =
    tpl.swatches
      .map(
        (s) => `<button type="button" class="swatch" style="background:${s.hex}" data-action="accent" data-hex="${s.hex}"
          aria-pressed="${s.hex.toUpperCase() === accent}" title="${escapeHtml(s.name)}" aria-label="${escapeHtml(s.name)}"></button>`,
      )
      .join("") +
    `<label class="custom-color">Custom <input type="color" id="custom-accent" value="${accent.toLowerCase()}"></label>`;

  const pairing = style.font_pairing || tpl.font_pairings[0].id;
  $("#fonts").innerHTML = tpl.font_pairings
    .map(
      (f) => `<label class="font-option"><input type="radio" name="font" data-action="font" value="${f.id}" ${f.id === pairing ? "checked" : ""}>
        ${escapeHtml(f.name)}</label>`,
    )
    .join("");

  for (const seg of $$("[data-seg]")) {
    const value = getPath(invoice, seg.dataset.seg);
    seg.innerHTML = seg.dataset.options
      .split(",")
      .map((pair) => {
        const [key, label] = pair.split(":");
        return `<button type="button" data-action="seg" data-path="${seg.dataset.seg}" data-value="${key}" aria-pressed="${key === value}">${label}</button>`;
      })
      .join("");
  }

  $("#options").innerHTML = tpl.options
    .map((o) => {
      const on = style.options[o.id] ?? o.default;
      return `<label class="check"><input type="checkbox" data-action="option" data-option="${o.id}" ${on ? "checked" : ""}> ${escapeHtml(o.label)}</label>`;
    })
    .join("");
}

document.addEventListener("change", (event) => {
  const el = event.target;
  if (el.id === "custom-accent") {
    invoice.style.accent = el.value.toUpperCase();
    changed({ style: true });
  } else if (el.dataset.action === "font") {
    invoice.style.font_pairing = el.value;
    changed();
  } else if (el.dataset.action === "option") {
    invoice.style.options[el.dataset.option] = el.checked;
    changed();
  }
});

// ------------------------------------------------------------------ click actions

document.addEventListener("click", (event) => {
  const el = event.target.closest("[data-action]");
  if (!el || el.tagName === "INPUT") return;
  const i = Number(el.dataset.index);
  switch (el.dataset.action) {
    case "terms": {
      invoice.due_date = Number(el.dataset.days) ? addDays(invoice.issue_date, Number(el.dataset.days)) : "";
      $("[data-path='due_date']").value = invoice.due_date;
      changed();
      break;
    }
    case "kv-add":
      getPath(invoice, el.dataset.list).push({ label: "", value: "" });
      renderKvLists();
      $$(`[data-path^='${el.dataset.list}.']`).at(-2)?.focus();
      changed();
      break;
    case "kv-remove":
      getPath(invoice, el.dataset.list).splice(i, 1);
      renderKvLists();
      changed();
      break;
    case "add-tax":
      invoice.taxes.push({ id: uid(), label: "", rate: "" });
      changed({ taxes: true });
      $$("#taxes input").at(-2)?.focus();
      break;
    case "tax-preset": {
      const added = TAX_PRESETS[el.dataset.preset].map((t) => ({ id: uid(), ...t }));
      invoice.taxes.push(...added);
      const items = invoice.items.filter((it) => it.kind === "item");
      if (items.every((it) => it.tax_ids.length === 0)) {
        for (const it of items) it.tax_ids = added.map((t) => t.id);
      }
      changed({ taxes: true });
      break;
    }
    case "remove-tax": {
      const [removed] = invoice.taxes.splice(i, 1);
      for (const it of invoice.items) it.tax_ids = it.tax_ids.filter((id) => id !== removed.id);
      changed({ taxes: true });
      break;
    }
    case "add-item": {
      const previous = [...invoice.items].reverse().find((it) => it.kind === "item");
      invoice.items.push(blankItem(previous ? previous.tax_ids : invoice.taxes.map((t) => t.id)));
      changed({ items: true });
      $$("#items .item-name").at(-1)?.focus();
      break;
    }
    case "add-section":
      invoice.items.push({ ...blankItem(), kind: "section", name: "" });
      invoice.items.push(blankItem([...invoice.items].reverse().find((it) => it.kind === "item")?.tax_ids || []));
      changed({ items: true });
      $$("#items .section .item-name").at(-1)?.focus();
      break;
    case "remove-item":
      invoice.items.splice(i, 1);
      changed({ items: true });
      break;
    case "move": {
      const j = i + Number(el.dataset.dir);
      if (j < 0 || j >= invoice.items.length) break;
      [invoice.items[i], invoice.items[j]] = [invoice.items[j], invoice.items[i]];
      changed({ items: true });
      break;
    }
    case "toggle-tax": {
      const item = invoice.items[i];
      const id = el.dataset.tax;
      item.tax_ids = item.tax_ids.includes(id) ? item.tax_ids.filter((t) => t !== id) : [...item.tax_ids, id];
      el.setAttribute("aria-pressed", String(item.tax_ids.includes(id)));
      changed();
      break;
    }
    case "template":
      invoice.style.template_id = el.dataset.id;
      invoice.style.accent = "";
      invoice.style.font_pairing = "";
      changed({ style: true });
      break;
    case "accent":
      invoice.style.accent = el.dataset.hex;
      changed({ style: true });
      break;
    case "seg":
      setPath(invoice, el.dataset.path, el.dataset.value);
      changed({ style: true });
      break;
    case "zoom":
      zoomIndex = Math.max(0, Math.min(ZOOM_STEPS.length - 1, zoomIndex + Number(el.dataset.step)));
      applyZoom();
      break;
  }
});

// ------------------------------------------------------------------ tabs

function selectTab(name) {
  const tab = $(`[role='tab'][data-tab='${name}']`) || $("[role='tab']");
  for (const other of $$("[role='tab']")) other.setAttribute("aria-selected", String(other === tab));
  for (const panel of $$(".tab-panel")) panel.hidden = panel.id !== `tab-${tab.dataset.tab}`;
  history.replaceState(null, "", `#/${tab.dataset.tab}`);
  $(".editor").scrollTop = 0;
}

for (const tab of $$("[role='tab']")) {
  tab.addEventListener("click", () => selectTab(tab.dataset.tab));
}

// ------------------------------------------------------------------ preview

function applyZoom() {
  const zoom = ZOOM_STEPS[zoomIndex];
  document.documentElement.style.setProperty("--zoom", zoom);
  $("#zoom-label").textContent = zoom === 1 ? "Fit" : `${Math.round(zoom * 100)}%`;
}

function schedulePreview() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(renderPreview, PREVIEW_DEBOUNCE_MS);
}

async function renderPreview() {
  previewController?.abort();
  previewController = new AbortController();
  const state = $("#preview-state");
  state.textContent = "Rendering…";
  state.classList.add("busy");
  try {
    const response = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ invoice, format: "svg" }),
      signal: previewController.signal,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(describeError(data));
    const pages = $("#pages");
    pages.innerHTML = data.pages.map((p, i) => `<img class="page" src="${p.src}" alt="Invoice page ${i + 1}">`).join("");
    $("#page-info").textContent = `${data.page_count} page${data.page_count === 1 ? "" : "s"}`;
    $("#warnings").innerHTML = data.warnings.map((w) => `<li>${escapeHtml(w)}</li>`).join("");
    renderTotals(data.totals);
    updateLineAmounts(data.line_amounts);
    state.textContent = "Up to date";
  } catch (error) {
    if (error.name === "AbortError") return;
    $("#warnings").innerHTML = `<li class="error">${escapeHtml(error.message)}</li>`;
    state.textContent = "Preview failed";
  } finally {
    state.classList.remove("busy");
  }
}

function describeError(data) {
  if (typeof data?.detail === "string") return data.detail;
  if (Array.isArray(data?.detail)) {
    return data.detail.map((d) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ");
  }
  return "Something went wrong";
}

// ------------------------------------------------------------------ top bar actions

$("#btn-pdf").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  button.textContent = "Preparing…";
  try {
    const response = await fetch("/api/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(invoice),
    });
    if (!response.ok) throw new Error(describeError(await response.json()));
    const blob = await response.blob();
    const match = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") || "");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = match ? match[1] : "invoice.pdf";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  } catch (error) {
    alert(`Could not create the PDF: ${error.message}`);
  } finally {
    button.disabled = false;
    button.textContent = "Download PDF";
  }
});

$("#btn-new").addEventListener("click", () => {
  if (!confirm("Start a new invoice? Your business details, taxes and style are kept; the client and items are cleared.")) return;
  const today = isoDate(new Date());
  const fresh = defaultInvoice();
  invoice = normalise({
    ...invoice,
    number: incrementNumber(invoice.number),
    issue_date: today,
    due_date: invoice.due_date ? addDays(today, 15) : "",
    reference: "",
    buyer: fresh.buyer,
    items: [blankItem(invoice.taxes.map((t) => t.id))],
    discount_type: "none",
    discount_value: "",
    amount_paid: "",
    stamp: "",
  });
  fillFields();
  changed();
});

$("#btn-sample").addEventListener("click", async () => {
  if (!confirm("Replace the current invoice with the sample invoice?")) return;
  invoice = normalise(await (await fetch("/api/sample")).json());
  fillFields();
  changed();
});

// ------------------------------------------------------------------ start-up

async function init() {
  applyZoom();
  if (location.hash.startsWith("#/")) selectTab(location.hash.slice(2));
  templates = await (await fetch("/api/templates")).json();
  invoice = loadStored() || normalise(await (await fetch("/api/sample")).json());
  fillFields();
  renderPreview();
}

init();
