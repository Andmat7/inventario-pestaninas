/* Starts the quick count for the logged-in store: catalog from the API, scanner, counters and keyboard flow */
async function start_app() {
  const session = require_session();
  if (!session) return;
  paint_icon_placeholders();
  select_store(session.store.name);
  try {
    await load_catalog();
  } catch (error) {
    show_toast(error.message);
  }
  bind_events();
  render();
  start_count_sync();
}

function bind_events() {
  const search = select("#search");
  search.addEventListener("keydown", handle_scan);
  search.addEventListener("input", render_rows);
  select("#scan-button").onclick = focus_scanner;
  select("#store").onclick = show_welcome;
  select("#reset").onclick = open_reset_sheet;
  select("#send").onclick = open_send_sheet;
  select("#backdrop").onclick = close_sheet;
  document.addEventListener("click", handle_document_click);
  document.addEventListener("change", handle_count_change);
  document.addEventListener("keydown", handle_count_enter);
  document.addEventListener("focusin", (event) => event.target.dataset?.countInput != null && event.target.select());
}

function handle_document_click(event) {
  const filter_button = event.target.closest("[data-filter]");
  if (filter_button) return set_filter(filter_button.dataset.filter);
  const view_target = event.target.closest("[data-view]");
  if (view_target) return open_product_detail(view_target.dataset.view);
  if (handle_fold_click(event)) return render_rows();
  const step_button = event.target.closest("[data-step]");
  if (!step_button) return;
  step_product_count(step_button.dataset.code, Number(step_button.dataset.step), step_button.dataset.mode);
  render();
}

function handle_fold_click(event) {
  const brand_button = event.target.closest("[data-brand]");
  if (brand_button) toggle_brand(brand_button.dataset.brand);
  const fold_all = event.target.closest("[data-fold-all]");
  if (fold_all) toggle_all_brands(JSON.parse(fold_all.dataset.foldAll));
  return Boolean(brand_button || fold_all);
}

function handle_count_change(event) {
  const { countInput: code, mode } = event.target.dataset ?? {};
  if (code == null) return;
  set_product_count(code, event.target.value, mode);
  render();
}

/* Typing a number and pressing Enter saves it and jumps "con código" → "sin código" → next product, so the keyboard never closes */
function handle_count_enter(event) {
  const { countInput: code, mode } = event.target.dataset ?? {};
  if (code == null || event.key !== "Enter") return;
  event.preventDefault();
  const next = next_counter(code, mode);
  set_product_count(code, event.target.value, mode);
  render();
  const next_input = next.code && select(`[data-count-input="${CSS.escape(next.code)}"][data-mode="${next.mode}"]`);
  if (next_input) next_input.focus();
  else show_toast(pending_products() ? `Faltan ${pending_products()}` : "¡Todo contado! 🎉");
}

function next_counter(code, mode) {
  if (mode === "labeled") return { code, mode: "unlabeled" };
  return { code: next_product_code(code), mode: "labeled" };
}

function next_product_code(code) {
  const products = visible_products(), index = products.findIndex((product) => product.code === code);
  return products[index + 1]?.code;
}

/* Keyboard-style barcode scanners type the code and press Enter: each read adds 1 to "con código",
   since a unit that scans has its barcode printed */
function handle_scan(event) {
  if (event.key !== "Enter") return;
  const scanned = event.target.value.trim();
  if (!strip_leading_zeros(scanned)) return;
  const product = find_product_by_scan(scanned);
  if (!product) return show_toast("Código no encontrado");
  event.target.value = "";
  step_product_count(product.code, 1, "labeled");
  open_brand(product.brand);
  render();
  show_toast(`${product.code}: ${mode_count(product.code, "labeled")} con código`);
  flash_product_row(product.code);
}

function flash_product_row(code) {
  const row = select(`.quick-row[data-code="${CSS.escape(code)}"]`);
  if (!row) return;
  row.classList.add("flash");
  row.scrollIntoView({ block: "center", behavior: "smooth" });
  setTimeout(() => row.classList.remove("flash"), 900);
}

function focus_scanner() {
  const search = select("#search");
  search.value = "";
  search.focus();
  render_rows();
  show_toast("Escanea: cada lectura suma 1");
}

start_app();
