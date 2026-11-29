/* Paints the upload screen: progress, brand chips, one row per product with a slot per photo */
const ALL_BRANDS = "Todas";
const MISSING_FILTER = "__missing";

let active_filter = ALL_BRANDS;

const select = (selector) => document.querySelector(selector);
const escape_html = (text) => String(text ?? "").replace(/[&<>"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[character]);

function render() {
  render_progress();
  render_chips();
  render_rows();
  render_save_bar();
}

function set_filter(filter) {
  active_filter = filter;
  render();
}

function render_progress() {
  const complete = complete_products(), total = PRODUCTS.length;
  select("#progress-title").textContent = `${complete} de ${total} con fotos`;
  select("#progress-subtitle").textContent = `${picked_photo_total()} fotos`;
  select("#progress-fill").style.width = Math.round((complete / total) * 100) + "%";
}

function render_chips() {
  const filters = [ALL_BRANDS, MISSING_FILTER, ...new Set(PRODUCTS.map((product) => product.brand))];
  select("#chips").innerHTML = filters.map(chip_button).join("");
}

function chip_button(filter) {
  const missing = PRODUCTS.length - complete_products();
  const label = filter === MISSING_FILTER ? `${ICONS.hourglass}Faltan ${missing}` : escape_html(filter);
  return `<button class="option ${filter === active_filter ? "active" : ""}" data-filter="${escape_html(filter)}">${label}</button>`;
}

function render_rows() {
  const products = PRODUCTS.filter(matches_filter);
  select("#product-list").innerHTML = products.length
    ? products.map(upload_row).join("")
    : `<div class="empty-state">¡Todos tienen fotos! 🎉</div>`;
}

function matches_filter(product) {
  if (active_filter === MISSING_FILTER) return !is_product_complete(product);
  return active_filter === ALL_BRANDS || product.brand === active_filter;
}

function upload_row(product) {
  const code = escape_html(product.code);
  return `<div class="upload-row ${is_product_complete(product) ? "done" : ""}">
    <span class="row-text"><b>${escape_html(product.name)}</b><small>${code} · ${escape_html(product.brand)}</small></span>
    <span class="photo-slots">${PHOTO_KINDS.map((photo_kind) => photo_slot(product.code, photo_kind)).join("")}</span>
  </div>`;
}

function photo_slot(code, { kind, label }) {
  const url = picked_photo_url(code, kind), target = `data-code="${escape_html(code)}" data-kind="${kind}"`;
  if (!url) return `<button class="photo-slot empty" data-pick ${target}>${ICONS.plus}<small>${label}</small></button>`;
  return `<span class="photo-slot filled">
    <button data-pick ${target} aria-label="Cambiar foto ${label}"><img src="${url}" alt="${label}"></button>
    <button class="remove-photo" data-remove ${target} aria-label="Quitar foto ${label}">${ICONS.close}</button>
    <small>${label}</small>
  </span>`;
}

function render_save_bar() {
  const total = picked_photo_total();
  select("#save").innerHTML = `${ICONS.cloud}${total ? `Guardar ${total} fotos` : "Elige fotos para guardar"}`;
  select("#save").classList.toggle("ghost", !total);
}
