/* Starts the app: welcome screen, scanner, events */
let welcome_choice = "";

function start_app() {
  paint_icon_placeholders();
  bind_events();
  render();
  if (!store_name) show_welcome();
}

function bind_events() {
  const search = select("#search");
  search.addEventListener("keydown", handle_scan);
  search.addEventListener("input", render);
  ["#scan-button", "#nav-scan"].forEach((id) => (select(id).onclick = focus_scanner));
  select("#nav-home").onclick = () => { set_filter(ALL_BRANDS); window.scrollTo({ top: 0, behavior: "smooth" }); };
  select("#nav-pending").onclick = () => set_filter(PENDING_FILTER);
  ["#bell", "#toggle-pending"].forEach((id) => (select(id).onclick = toggle_pending_filter));
  select("#nav-reset").onclick = open_reset_sheet;
  ["#nav-send", "#banner-send"].forEach((id) => (select(id).onclick = open_send_sheet));
  select("#location").onclick = show_welcome;
  select("#backdrop").onclick = close_sheet;
  bind_welcome_events();
  document.addEventListener("click", handle_document_click);
  document.addEventListener("change", handle_count_input);
}

const toggle_pending_filter = () => set_filter(active_filter === PENDING_FILTER ? ALL_BRANDS : PENDING_FILTER);

function handle_document_click(event) {
  const filter_button = event.target.closest("[data-filter]");
  if (filter_button) return set_filter(filter_button.dataset.filter);
  const step_button = event.target.closest("[data-step]");
  if (step_button) {
    step_product_count(step_button.dataset.code, Number(step_button.dataset.step));
    return render();
  }
  const view_target = event.target.closest("[data-view]");
  if (view_target) open_product_detail(view_target.dataset.view);
}

function handle_count_input(event) {
  const code = event.target.dataset?.countInput;
  if (code == null) return;
  set_product_count(code, event.target.value);
  render();
}

/* Keyboard-style barcode scanners type the code and press Enter: each read adds 1 */
function handle_scan(event) {
  if (event.key !== "Enter") return;
  const scanned = event.target.value.trim();
  if (!strip_leading_zeros(scanned)) return;
  const product = find_product_by_scan(scanned);
  if (!product) return show_toast("Código no encontrado");
  event.target.value = "";
  step_product_count(product.code, 1);
  render();
  show_toast(`${product.code}: ${daily_count.counts[product.code]}`);
  flash_product_card(product.code);
}

function flash_product_card(code) {
  const card = select(`.product-card[data-code="${CSS.escape(code)}"]`);
  if (!card) return;
  card.classList.add("flash");
  card.scrollIntoView({ block: "center", behavior: "smooth" });
  setTimeout(() => card.classList.remove("flash"), 900);
}

function focus_scanner() {
  const search = select("#search");
  search.value = "";
  search.focus();
  window.scrollTo({ top: 0, behavior: "smooth" });
  show_toast("Escanea: cada lectura suma 1");
}

/* ---------- Welcome screen ---------- */
function show_welcome() {
  welcome_choice = store_name;
  select("#skip").style.visibility = store_name ? "visible" : "hidden";
  select("#other-store").value = store_name && !STORES.includes(store_name) ? store_name : "";
  paint_store_options();
  select("#welcome").classList.remove("hidden");
}

function paint_store_options() {
  select("#welcome-stores").innerHTML = STORES
    .map((store) => `<button class="option ${store === welcome_choice ? "active" : ""}" data-store="${escape_html(store)}">${escape_html(store)}</button>`)
    .join("");
}

function bind_welcome_events() {
  select("#welcome-stores").onclick = (event) => {
    const option = event.target.closest("[data-store]");
    if (!option) return;
    welcome_choice = option.dataset.store;
    select("#other-store").value = "";
    paint_store_options();
  };
  select("#other-store").oninput = (event) => {
    if (event.target.value.trim()) { welcome_choice = ""; paint_store_options(); }
  };
  select("#start").onclick = start_counting;
  select("#skip").onclick = () => select("#welcome").classList.add("hidden");
}

function start_counting() {
  const chosen_store = select("#other-store").value.trim() || welcome_choice;
  if (!chosen_store) return show_toast("Elige o escribe una tienda");
  select_store(chosen_store);
  select("#welcome").classList.add("hidden");
  render();
  show_toast(`Hola ${chosen_store} 👋`);
}

start_app();
