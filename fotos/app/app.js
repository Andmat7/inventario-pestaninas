/* Photo screen: each slot opens the camera or gallery (or takes a dragged or pasted photo) and the photo uploads right away */
const CLICK_ACTIONS = {
  filter: ({ filter }) => set_filter(filter),
  pick: ({ product, kind }) => show_slot_options(find_product(product), kind),
  takePhoto: ({ product, kind }) => open_photo_picker(product, kind),
  pasteClipboard: ({ product, kind }) => paste_from_clipboard({ product_id: product, kind }),
  replace: ({ product, kind }) => confirm_replace(product, kind),
  remove: ({ product, kind }) => remove_photo(product, kind),
  retry: ({ product, kind }) => send_photo(product, kind, slot_upload(product, kind).file),
  skipReason: ({ product, kind, skipReason }) => mark_skipped(product, kind, skipReason),
  chooseProduct: ({ chooseProduct }) => choose_product(chooseProduct),
};
const CLICK_SELECTOR = "[data-filter],[data-pick],[data-replace],[data-remove],[data-retry],[data-take-photo],[data-paste-clipboard],[data-skip-reason],[data-choose-product]";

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
  bind_image_input(place_image);
}

function handle_document_click(event) {
  const target = event.target.closest(CLICK_SELECTOR);
  if (!target) return event.target.id === "backdrop" && close_photo_sheet();
  const action = Object.keys(CLICK_ACTIONS).find((name) => name in target.dataset);
  CLICK_ACTIONS[action](target.dataset);
}

function open_photo_picker(product_id, kind) {
  close_photo_sheet();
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
  const file = event.target.files[0], slot = pending_slot;
  pending_slot = undefined;
  if (file && slot) deliver_image(slot, () => file, place_image);
}

function place_image(slot, file) {
  close_photo_sheet();
  send_photo(slot.product_id, slot.kind, file);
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

async function mark_skipped(product_id, kind, reason) {
  close_photo_sheet();
  try {
    save_skip(product_id, await skip_slot_on_server(product_id, kind, reason));
    show_toast(`«${kind_label(kind)}»: ${SKIP_REASONS[reason]}`);
  } catch (error) {
    show_toast(is_offline_error(error) ? "Sin conexión: no se pudo marcar" : error.message);
  }
  render();
}

async function remove_photo(product_id, kind) {
  const had_photo = Boolean(saved_photo(find_product(product_id), kind));
  try {
    await delete_saved_photo(product_id, kind);
    clear_slot(product_id, kind);
    show_toast(had_photo ? "Foto quitada" : "Casilla abierta otra vez");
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
