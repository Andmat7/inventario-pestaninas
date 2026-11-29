/* Paints the home screen: header, progress banner, brand filters, product grid and bottom navigation */
const ALL_BRANDS = "Todas";
const PENDING_FILTER = "__pend";
const BRAND_ICONS = { Todas: ICONS.list, Esika: ICONS.sparkle, Cyzone: ICONS.star, Lbel: ICONS.drop, Yanbal: ICONS.gem, Maquillaje: ICONS.brush, [PENDING_FILTER]: ICONS.hourglass };

let active_filter = ALL_BRANDS;

const select = (selector) => document.querySelector(selector);
const select_all = (selector) => document.querySelectorAll(selector);
const escape_html = (text) => String(text ?? "").replace(/[&<>"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[character]);
const format_time = (timestamp) => new Date(timestamp).toLocaleTimeString("es-CO", { hour: "numeric", minute: "2-digit" });

function render() {
  render_header();
  render_progress();
  render_categories();
  render_navigation();
  render_products();
}

function set_filter(filter) {
  active_filter = filter;
  render();
}

function render_header() {
  const pending = pending_products();
  select("#location").innerHTML = `${ICONS.pin}${escape_html(store_name || "Elegir tienda")}${ICONS.chevron_down}`;
  select("#greeting").innerHTML = `Hola, <span>${escape_html(store_name || "equipo")}</span>`;
  select("#today").textContent = "Cuenta tus pestañinas · " + new Date().toLocaleDateString("es-CO", { weekday: "long", day: "numeric", month: "long" });
  select("#bell").innerHTML = ICONS.bell + (pending ? `<b>${pending}</b>` : "");
}

function render_progress() {
  const counted = counted_products(), total = PRODUCTS.length, pending = total - counted;
  const percent = Math.round((counted / total) * 100);
  const updated = daily_count.updatedAt ? " · " + format_time(daily_count.updatedAt) : "";
  select("#progress-fill").style.width = percent + "%";
  select("#progress").classList.toggle("lit", counted > 0 && counted < total);
  select("#progress-title").innerHTML = `${counted} de ${total}<br>contados`;
  select("#progress-subtitle").textContent = `${total_units()} unidades · ${pending ? `faltan ${pending}` : "¡todo contado!"}${updated}`;
  select("#progress-percent").textContent = percent + "%";
  select("#send-status").innerHTML = daily_count.sentAt ? `${ICONS.check}Enviado ${format_time(daily_count.sentAt)}` : `${ICONS.cloud}Sin enviar`;
}

function render_categories() {
  const filters = [ALL_BRANDS, ...new Set(PRODUCTS.map((product) => product.brand)), PENDING_FILTER];
  select("#categories").innerHTML = filters.map(category_button).join("");
}

function category_button(filter) {
  const label = filter === PENDING_FILTER ? `Sin contar (${pending_products()})` : escape_html(filter);
  const active = filter === active_filter ? "active" : "";
  return `<button class="category ${active}" data-filter="${escape_html(filter)}"><span class="icon-circle">${BRAND_ICONS[filter] || ICONS.sparkle}</span>${label}</button>`;
}

function render_navigation() {
  const showing_pending = active_filter === PENDING_FILTER;
  select("#nav-home").classList.toggle("active", !showing_pending);
  select("#nav-pending").classList.toggle("active", showing_pending);
  select("#nav-send").innerHTML = `${ICONS.send}Enviar${daily_count.sentAt ? "" : '<i class="notification-dot"></i>'}`;
}

function render_products() {
  const products = filtered_products(), showing_pending = active_filter === PENDING_FILTER;
  const empty_message = showing_pending ? "¡Todo contado! 🎉" : "Sin resultados 🔍";
  select("#list-title").textContent = `${showing_pending ? "Sin contar" : "Productos"} (${products.length})`;
  select("#toggle-pending").innerHTML = `${showing_pending ? "Ver todos" : "Ver pendientes"} ${ICONS.arrow}`;
  select("#product-list").innerHTML = products.length ? products.map(product_card).join("") : `<div class="empty-state">${empty_message}</div>`;
}

function product_card(product) {
  const units = daily_count.counts[product.code], stock = EXPECTED_STOCK[product.code], code = escape_html(product.code);
  return `<div class="product-card ${units != null ? "done" : ""}" data-code="${code}">
    <div class="photo" data-view="${code}" title="Ver detalle">${photo_tag(product, "store")}
      <span class="status-icon">${units != null ? ICONS.check : ICONS.plus}</span>
      <span class="badge">${escape_html(product.brand)}${stock != null ? ` · Stock ${stock}` : ""}</span></div>
    <div class="name" data-view="${code}">${escape_html(product.name)}</div>
    <div class="codes"><b>${code}</b><small>${escape_html(product.barcode)}</small></div>
    <div class="mini-counter">
      <button class="minus" data-step="-1" data-code="${code}" aria-label="Restar">−</button>
      <input type="number" inputmode="numeric" min="0" placeholder="0" value="${units ?? ""}" data-count-input="${code}" aria-label="Cantidad">
      <button class="plus" data-step="1" data-code="${code}" aria-label="Sumar">+</button>
    </div>
  </div>`;
}

function filtered_products() {
  const query = normalize_text(select("#search").value.trim());
  return PRODUCTS.filter((product) => matches_filter(product) && matches_query(product, query));
}

function matches_filter(product) {
  if (active_filter === PENDING_FILTER) return daily_count.counts[product.code] == null;
  return active_filter === ALL_BRANDS || product.brand === active_filter;
}

function matches_query(product, query) {
  if (!query) return true;
  const text = normalize_text(`${product.name} ${product.code} ${product.brand}`);
  return text.includes(query) || strip_leading_zeros(product.barcode).includes(strip_leading_zeros(query));
}
