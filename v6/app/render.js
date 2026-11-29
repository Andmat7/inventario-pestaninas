/* Paints the quick count screen: progress, brand chips, product rows and the send bar */
const ALL_BRANDS = "Todas";
const PENDING_FILTER = "__pend";

let active_filter = ALL_BRANDS;

const select = (selector) => document.querySelector(selector);
const select_all = (selector) => document.querySelectorAll(selector);
const escape_html = (text) => String(text ?? "").replace(/[&<>"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[character]);
const format_time = (timestamp) => new Date(timestamp).toLocaleTimeString("es-CO", { hour: "numeric", minute: "2-digit" });

function render() {
  render_header();
  render_chips();
  render_rows();
  render_send_bar();
}

function set_filter(filter) {
  active_filter = filter;
  render();
}

function render_header() {
  const counted = counted_products(), total = PRODUCTS.length, percent = Math.round((counted / total) * 100);
  select("#store").innerHTML = `${ICONS.pin}${escape_html(store_name || "Elegir tienda")}${ICONS.chevron_down}`;
  select("#progress-title").textContent = `${counted} de ${total} contados`;
  select("#progress-subtitle").textContent = `${total_units()} u · ${labels_to_print()} etiquetas · ${percent}%`;
  select("#progress-fill").style.width = percent + "%";
  select("#progress").classList.toggle("lit", counted > 0 && counted < total);
}

function render_chips() {
  const filters = [ALL_BRANDS, PENDING_FILTER, ...new Set(PRODUCTS.map((product) => product.brand))];
  select("#chips").innerHTML = filters.map(chip_button).join("");
}

function chip_button(filter) {
  const label = filter === PENDING_FILTER ? `${ICONS.hourglass}Faltan ${pending_products()}` : escape_html(filter);
  return `<button class="option ${filter === active_filter ? "active" : ""}" data-filter="${escape_html(filter)}">${label}</button>`;
}

function render_rows() {
  const products = filtered_products();
  const empty_message = active_filter === PENDING_FILTER ? "¡Todo contado! 🎉" : "Sin resultados 🔍";
  const groups = Object.entries(group_by_brand(products));
  select("#product-list").innerHTML = products.length
    ? fold_all_button(groups.map(([brand]) => brand)) + groups.map(([brand, items]) => brand_group(brand, items)).join("")
    : `<div class="empty-state">${empty_message}</div>`;
}

function fold_all_button(brands) {
  if (search_query() || brands.length < 2) return "";
  const label = are_all_folded(brands) ? "Abrir todas" : "Cerrar todas";
  return `<button class="fold-all" data-fold-all="${escape_html(JSON.stringify(brands))}">${ICONS.chevron_down}${label}</button>`;
}

function brand_group(brand, products) {
  const is_open = is_brand_open(brand, search_query());
  const counted = products.filter((product) => is_product_counted(product.code)).length;
  return `<button class="brand-title ${is_open ? "open" : ""}" data-brand="${escape_html(brand)}" aria-expanded="${is_open}">
    ${ICONS.chevron_down}${escape_html(brand)}<small>${counted}/${products.length}</small>
  </button>${is_open ? products.map(product_row).join("") : ""}`;
}

// A product can have every unit with its barcode printed, only some, or none, so each row counts both

function product_row(product) {
  const code = escape_html(product.code);
  return `<div class="quick-row ${is_product_counted(product.code) ? "done" : ""}" data-code="${code}">
    <button class="row-photo" data-view="${code}" aria-label="Ver detalle">${photo_tag(product, "box")}<i>${ICONS.check}</i></button>
    <span class="row-text"><b data-view="${code}">${escape_html(product.name)}</b><small>${code}${total_note(product.code)}</small></span>
    <span class="row-counters">${row_counter(product.code, "labeled")}${row_counter(product.code, "unlabeled")}</span>
  </div>`;
}

function row_counter(code, mode) {
  const units = mode_count(code, mode), target = `data-code="${escape_html(code)}" data-mode="${mode}"`;
  return `<span class="row-counter ${mode}"><small>${COUNT_LABELS[mode]}</small>
    <button class="minus" data-step="-1" ${target} aria-label="Restar ${COUNT_LABELS[mode]}">−</button>
    <input type="number" inputmode="numeric" min="0" placeholder="–" value="${units ?? ""}" data-count-input="${escape_html(code)}" data-mode="${mode}" enterkeyhint="next" aria-label="${COUNT_LABELS[mode]}">
    <button class="plus" data-step="1" ${target} aria-label="Sumar ${COUNT_LABELS[mode]}">+</button>
  </span>`;
}

const total_note = (code) => (is_product_counted(code) ? ` · <em>Total ${product_units(code)}</em>` : "");

function render_send_bar() {
  const status = daily_count.sentAt ? `${ICONS.check}Enviado ${format_time(daily_count.sentAt)}` : `${ICONS.send}Enviar conteo`;
  select("#send").innerHTML = status;
  select("#send").classList.toggle("ghost", Boolean(daily_count.sentAt));
}

function filtered_products() {
  const query = search_query();
  return PRODUCTS.filter((product) => matches_filter(product) && matches_query(product, query));
}

const visible_products = () => filtered_products().filter((product) => is_brand_open(product.brand, search_query()));

const search_query = () => normalize_text(select("#search").value.trim());

function matches_filter(product) {
  if (active_filter === PENDING_FILTER) return !is_product_counted(product.code);
  return active_filter === ALL_BRANDS || product.brand === active_filter;
}

function matches_query(product, query) {
  if (!query) return true;
  const text = normalize_text(`${product.name} ${product.code} ${product.legacy_code ?? ""} ${product.brand}`);
  return text.includes(query) || strip_leading_zeros(product.barcode).includes(strip_leading_zeros(query));
}
