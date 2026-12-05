/* Paints the photo screen: progress, brand chips, one row per product with a slot per photo */
const ALL_BRANDS = "Todas";
const MISSING_FILTER = "__missing";

let active_filter = ALL_BRANDS;

const select = (selector) => document.querySelector(selector);
const escape_html = (text) => String(text ?? "").replace(/[&<>"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[character]);

function render() {
  render_progress();
  render_chips();
  render_rows();
}

function set_filter(filter) {
  active_filter = filter;
  render();
}

function render_progress() {
  const complete = complete_products(), total = photo_state.products.length;
  select("#progress-title").textContent = `${complete}/${total} completos`;
  select("#progress-subtitle").textContent = `${saved_photo_total()} fotos`;
  select("#progress-fill").style.width = (total ? Math.round((complete / total) * 100) : 0) + "%";
}

function render_chips() {
  const filters = [ALL_BRANDS, MISSING_FILTER, ...new Set(photo_state.products.map((product) => product.brand))];
  select("#chips").innerHTML = filters.map(chip_button).join("");
}

function chip_button(filter) {
  const missing = photo_state.products.length - complete_products();
  const label = filter === MISSING_FILTER ? `${ICONS.hourglass}Faltan fotos (${missing})` : escape_html(filter);
  return `<button class="option ${filter === active_filter ? "active" : ""}" data-filter="${escape_html(filter)}">${label}</button>`;
}

function render_rows() {
  const products = photo_state.products.filter(matches_filter);
  select("#product-list").innerHTML = products.length
    ? products.map(upload_row).join("")
    : `<div class="empty-state">¡Todos tienen fotos! 🎉</div>`;
}

function matches_filter(product) {
  if (active_filter === MISSING_FILTER) return !is_product_complete(product);
  return active_filter === ALL_BRANDS || product.brand === active_filter;
}

function upload_row(product) {
  const codes = [product.id, product.barcodes[0], product.legacy_code].filter(Boolean).map(escape_html).join(" · ");
  return `<div class="upload-row ${is_product_complete(product) ? "done" : ""}" data-product-row="${escape_html(product.id)}">
    <span class="row-text"><b>${escape_html(product.name)}</b><small>${codes} · ${escape_html(product.brand)}</small></span>
    <span class="photo-slots">${PHOTO_KINDS.map((photo_kind) => photo_slot(product, photo_kind)).join("")}</span>
  </div>`;
}

// Every slot carries data-slot so a dragged or pasted photo knows where it goes
function photo_slot(product, { kind, label }) {
  const target = `data-product="${escape_html(product.id)}" data-kind="${kind}"`;
  const upload = slot_upload(product.id, kind), saved = saved_photo(product, kind), skip = saved_skip(product, kind);
  const [state, content, caption = label] = upload ? upload_slot(upload, target, label)
    : saved ? filled_slot(saved, target, label)
    : skip ? skipped_slot(skip, target, label)
    : empty_slot(target, label);
  return `<span class="photo-slot ${state}" data-slot ${target}>${content}<small>${caption}</small></span>`;
}

function empty_slot(target, label) {
  return ["empty", `<button class="slot-main" data-pick ${target} aria-label="Foto ${label}: tomar, pegar o marcar sin foto" title="Toca para ver las opciones, o arrastra / pega (Ctrl+V) una foto aquí">${ICONS.plus}</button>`];
}

function filled_slot(saved, target, label) {
  return ["filled", `<button class="slot-main" data-replace ${target} aria-label="Cambiar foto ${label}"><img src="${escape_html(saved.url)}" alt="${label}"></button>
    <button class="remove-photo" data-remove ${target} aria-label="Quitar foto ${label}">${ICONS.close}</button>`];
}

// Tapping a skipped slot opens the same options: the store may find the product later
function skipped_slot(skip, target, label) {
  const icon = skip.reason === "not_needed" ? ICONS.check : ICONS.search;
  return ["skipped", `<button class="slot-main" data-pick ${target} aria-label="Foto ${label}: tomar, pegar o cambiar la marca">${icon}<em>${SKIP_REASONS[skip.reason]}</em></button>
    <button class="remove-photo" data-remove ${target} aria-label="Quitar «${SKIP_REASONS[skip.reason]}»">${ICONS.close}</button>`];
}

function upload_slot(upload, target, label) {
  const preview = `<img src="${upload.preview_url}" alt="${label}">`;
  if (upload.status === "failed") {
    return ["failed", `<button class="slot-main" data-retry ${target} aria-label="Reintentar ${label}">${preview}<i>${ICONS.reset}</i></button>`, "Reintentar"];
  }
  return ["uploading", `<span class="slot-main" style="--progress:${upload.progress}%">${preview}<i class="slot-progress"></i></span>`, `Subiendo ${upload.progress}%`];
}

function flash_product_row(product_id) {
  const row = select(`[data-product-row="${CSS.escape(product_id)}"]`);
  if (!row) return;
  row.classList.add("flash");
  row.scrollIntoView({ block: "center", behavior: "smooth" });
  setTimeout(() => row.classList.remove("flash"), 1200);
}
