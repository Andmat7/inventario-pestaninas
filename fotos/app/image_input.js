/* Photos that arrive without the file picker: dragged from another window or tab, or pasted after "Copiar imagen".
   The target is the slot under the mouse (or the focused one); a row without a precise slot takes its first open slot */
const SERVER_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp", "image/heic"];

class ImageInputError extends Error {}

let hovered_slot_element, image_handler;

function bind_image_input(on_image) {
  image_handler = on_image;
  document.addEventListener("pointerover", (event) => (hovered_slot_element = event.target.closest("[data-slot],[data-product-row]")));
  document.addEventListener("dragover", handle_drag_over);
  document.addEventListener("dragleave", (event) => event.target.closest?.("[data-slot],[data-product-row]")?.classList.remove("drop-target"));
  document.addEventListener("drop", (event) => handle_drop(event, on_image));
  document.addEventListener("paste", (event) => handle_paste(event, on_image));
}

// Without preventDefault on every dragover, dropping an image anywhere makes the browser leave the page to show it
function handle_drag_over(event) {
  event.preventDefault();
  const zone = event.target.closest("[data-slot],[data-product-row]");
  document.querySelectorAll(".drop-target").forEach((element) => element !== zone && element.classList.remove("drop-target"));
  zone?.classList.add("drop-target");
  event.dataTransfer.dropEffect = zone ? "copy" : "none";
}

async function handle_drop(event, on_image) {
  event.preventDefault();
  document.querySelectorAll(".drop-target").forEach((element) => element.classList.remove("drop-target"));
  const slot = slot_for_element(event.target.closest("[data-slot],[data-product-row]"));
  if (!slot) return;
  await deliver_image(slot, () => image_from_transfer(event.dataTransfer), on_image);
}

// Text pasted in the search box stays text: only a clipboard holding an image is taken
function handle_paste(event, on_image) {
  const file = [...event.clipboardData.files].find((item) => item.type.startsWith("image/"));
  const image_url = file ? "" : image_url_in_html(event.clipboardData.getData("text/html"));
  if (!file && !image_url) return;
  event.preventDefault();
  const focused_slot = document.activeElement?.closest("[data-slot]");
  const slot = slot_for_element(focused_slot || hovered_slot_element);
  if (!slot) return show_toast("Toca el + de la foto donde va y pégala ahí");
  deliver_image(slot, () => file || download_image(image_url), on_image);
}

// The "Pegar" button reads the clipboard itself; the browser may ask for permission or refuse, and Ctrl+V still works
async function paste_from_clipboard(slot) {
  let items;
  try {
    items = await navigator.clipboard.read();
  } catch {
    return show_toast("El navegador no dejó leer lo copiado: pega con Ctrl+V");
  }
  const item = items.find((clipboard_item) => clipboard_item.types.some((type) => type.startsWith("image/")));
  if (!item) return show_toast("No hay ninguna foto copiada");
  const type = item.types.find((item_type) => item_type.startsWith("image/"));
  deliver_image(slot, async () => new File([await item.getType(type)], "pegada", { type }), image_handler);
}

async function deliver_image(slot, read_image, on_image) {
  try {
    on_image(slot, await server_ready_image(await read_image()));
  } catch (error) {
    if (!(error instanceof ImageInputError)) throw error;
    show_toast(error.message);
  }
}

function slot_for_element(element) {
  if (!element) return undefined;
  const { product, kind, productRow } = element.dataset;
  if (kind) return { product_id: product, kind };
  const open_kind = first_open_kind(productRow);
  if (!open_kind) show_toast("Este producto ya está completo: suelta la foto sobre la casilla que quieres cambiar");
  return open_kind && { product_id: productRow, kind: open_kind };
}

// A file is the best case; some browsers only give the page's link to the image, so it is downloaded
function image_from_transfer(transfer) {
  const file = [...transfer.files].find((item) => item.type.startsWith("image/"));
  if (file) return file;
  if (transfer.files.length) throw new ImageInputError("El archivo no es una imagen");
  const image_url = image_url_in_html(transfer.getData("text/html")) || transfer.getData("text/uri-list").split(/\r?\n/).find((line) => line && !line.startsWith("#"));
  if (!image_url) throw new ImageInputError("Eso no es una imagen");
  return download_image(image_url);
}

function image_url_in_html(html) {
  if (!html) return "";
  return new DOMParser().parseFromString(html, "text/html").querySelector("img")?.getAttribute("src") || "";
}

// Many sites do not let another page download their images; copying and pasting the image always works
async function download_image(image_url) {
  let response;
  try {
    response = await fetch(image_url);
  } catch {
    throw new ImageInputError("Esa página no deja traer la imagen. Clic derecho sobre ella → «Copiar imagen» y pégala aquí con Ctrl+V");
  }
  const blob = await response.blob();
  if (!response.ok || !blob.type.startsWith("image/")) throw new ImageInputError("Eso no es una imagen");
  return new File([blob], "foto", { type: blob.type });
}

// The server keeps jpeg, png, webp or heic; other images (gif, avif, bmp…) are redrawn as png
async function server_ready_image(file) {
  if (!file.type.startsWith("image/")) throw new ImageInputError("El archivo no es una imagen");
  if (SERVER_IMAGE_TYPES.includes(file.type)) return file;
  const bitmap = await createImageBitmap(file).catch(() => {
    throw new ImageInputError("No se pudo leer esa imagen");
  });
  const canvas = Object.assign(document.createElement("canvas"), { width: bitmap.width, height: bitmap.height });
  canvas.getContext("2d").drawImage(bitmap, 0, 0);
  const png = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  return new File([png], "foto.png", { type: "image/png" });
}
