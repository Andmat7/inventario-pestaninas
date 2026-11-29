/* Photo screen: each slot opens the camera or gallery and the photo uploads right away */
let pending_slot;

async function start_app() {
  const session = require_session();
  if (!session) return;
  paint_icon_placeholders();
  select("#store-name").textContent = session.store.name;
  bind_events();
  await load_photos();
}

async function load_photos() {
  try {
    set_product_set(await load_product_set());
  } catch (error) {
    show_toast(is_offline_error(error) ? "Sin conexión: no se pudieron cargar las fotos" : error.message);
  }
  render();
}

function bind_events() {
  select("#photo-picker").addEventListener("change", handle_photo_picked);
  select("#search").addEventListener("keydown", handle_search);
  select("#logout").onclick = logout;
  document.addEventListener("click", handle_document_click);
}

function handle_document_click(event) {
  const target = event.target.closest("[data-filter],[data-pick],[data-replace],[data-remove],[data-retry],[data-choose-product]");
  if (!target) return event.target.id === "backdrop" && close_photo_sheet();
  const { filter, product, kind, chooseProduct } = target.dataset;
  if (filter) set_filter(filter);
  else if ("pick" in target.dataset) open_photo_picker(product, kind);
  else if ("replace" in target.dataset) confirm_replace(product, kind);
  else if ("remove" in target.dataset) remove_photo(product, kind);
  else if ("retry" in target.dataset) send_photo(product, kind, slot_upload(product, kind).file);
  else if (chooseProduct) choose_product(chooseProduct);
}

function open_photo_picker(product_id, kind) {
  pending_slot = { product_id, kind };
  const picker = select("#photo-picker");
  picker.value = "";
  picker.click();
}

async function confirm_replace(product_id, kind) {
  const product = find_product(product_id);
  const confirmed = await ask_confirmation({ title: `¿Cambiar la foto «${kind_label(kind)}»?`, text: product.name, confirm_label: "Elegir otra foto" });
  if (confirmed) open_photo_picker(product_id, kind);
}

function handle_photo_picked(event) {
  const file = event.target.files[0];
  if (!file || !pending_slot) return;
  if (!file.type.startsWith("image/")) return show_toast("El archivo no es una imagen");
  send_photo(pending_slot.product_id, pending_slot.kind, file);
  pending_slot = undefined;
}

// No signal: the photo stays with "Reintentar". The server said no (not an image, too big): the reason is shown instead
async function send_photo(product_id, kind, file) {
  start_upload(product_id, kind, file);
  render();
  try {
    const photo = await upload_photo(product_id, kind, file, (progress) => { set_upload_progress(product_id, kind, progress); render_rows(); });
    finish_upload(product_id, kind, photo);
    show_toast("Foto guardada ✓");
  } catch (error) {
    if (is_offline_error(error)) fail_upload(product_id, kind);
    else forget_upload(product_id, kind);
    show_toast(is_offline_error(error) ? "Se cortó la señal. Toca la foto para reintentar" : error.message);
  }
  render();
}

async function remove_photo(product_id, kind) {
  try {
    await delete_saved_photo(product_id, kind);
    remove_saved_photo(product_id, kind);
    show_toast("Foto quitada");
  } catch (error) {
    show_toast(is_offline_error(error) ? "Sin conexión: no se pudo quitar" : error.message);
  }
  render();
}

async function handle_search(event) {
  const code = event.target.value.trim();
  if (event.key !== "Enter" || !code) return;
  try {
    const { products } = await lookup_code(code);
    if (!products.length) return show_toast("Código no encontrado");
    event.target.value = "";
    if (products.length === 1) return choose_product(products[0].id);
    show_product_choices(code, products);
  } catch (error) {
    show_toast(is_offline_error(error) ? "Sin conexión" : error.message);
  }
}

function choose_product(product_id) {
  close_photo_sheet();
  set_filter(ALL_BRANDS);
  flash_product_row(product_id);
}

start_app();
