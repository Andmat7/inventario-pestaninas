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
  render_mode_switch();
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
  select("#progress-subtitle").textContent = `${total_units()} u · ${percent}%`;
  select("#progress-fill").style.width = percent + "%";
  select("#progress").classList.toggle("lit", counted > 0 && counted < total);
}

function set_counting_mode(mode) {
  counting_mode = mode;
  render();
  show_toast(mode === "labeled" ? "Contando con código de barras" : "Contando sin código: etiquetas por imprimir");
}

function render_mode_switch() {
  select_all("#mode-switch [data-mode]").forEach((button) => button.classList.toggle("active", button.dataset.mode === counting_mode));
  const labels = labels_to_print();
  select('#mode-switch [data-mode="unlabeled"]').innerHTML = `${ICONS.tag}Sin código${labels ? `<b>${labels}</b>` : ""}`;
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
  select("#product-list").innerHTML = products.length
    ? Object.entries(group_by_brand(products)).map(([brand, items]) => brand_group(brand, items)).join("")
    : `<div class="empty-state">${empty_message}</div>`;
}

const brand_group = (brand, products) => `<h3 class="brand-title">${escape_html(brand)}<small>${products.length}</small></h3>${products.map(product_row).join("")}`;

function product_row(product) {
  const units = mode_count(product.code), code = escape_html(product.code);
  return `<div class="quick-row ${is_product_counted(product.code) ? "done" : ""}" data-code="${code}">
    <button class="row-photo" data-view="${code}" aria-label="Ver detalle">${photo_tag(product, "box")}<i>${ICONS.check}</i></button>
    <span class="row-text"><b data-view="${code}">${escape_html(product.name)}</b><small>${code}${other_mode_note(product.code)}</small></span>
    <span class="row-counter">
      <button class="minus" data-step="-1" data-code="${code}" aria-label="Restar">−</button>
      <input type="number" inputmode="numeric" min="0" placeholder="–" value="${units ?? ""}" data-count-input="${code}" enterkeyhint="next" aria-label="Cantidad">
      <button class="plus" data-step="1" data-code="${code}" aria-label="Sumar">+</button>
    </span>
  </div>`;
}

// Shows the count kept in the other mode so the counter never loses sight of it
function other_mode_note(code) {
  const other_mode = counting_mode === "labeled" ? "unlabeled" : "labeled";
  const units = mode_count(code, other_mode);
  if (units == null) return "";
  return `<em>${other_mode === "labeled" ? ICONS.scan : ICONS.tag}${units} ${other_mode === "labeled" ? "con código" : "sin código"}</em>`;
}

function render_send_bar() {
  const status = daily_count.sentAt ? `${ICONS.check}Enviado ${format_time(daily_count.sentAt)}` : `${ICONS.send}Enviar conteo`;
  select("#send").innerHTML = status;
  select("#send").classList.toggle("ghost", Boolean(daily_count.sentAt));
}

function filtered_products() {
  const query = normalize_text(select("#search").value.trim());
  return PRODUCTS.filter((product) => matches_filter(product) && matches_query(product, query));
}

function matches_filter(product) {
  if (active_filter === PENDING_FILTER) return !is_product_counted(product.code);
  return active_filter === ALL_BRANDS || product.brand === active_filter;
}

function matches_query(product, query) {
  if (!query) return true;
  const text = normalize_text(`${product.name} ${product.code} ${product.brand}`);
  return text.includes(query) || strip_leading_zeros(product.barcode).includes(strip_leading_zeros(query));
}
