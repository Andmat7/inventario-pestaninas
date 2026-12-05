/* Products of the set with their saved photos and skipped slots, plus uploads that are running or failed
   (a failed upload keeps its file, so "Reintentar" does not ask to pick the photo again) */
const PHOTO_KINDS = [
  { kind: "wrapped", label: "Con envoltorio" },
  { kind: "unwrapped", label: "Sin envoltorio" },
  { kind: "open", label: "Destapada" },
  { kind: "barcode", label: "Código de barras" },
];
const SKIP_REASONS = { not_needed: "No es necesario", not_found: "No encontré" };
const SET_ID = "pestaninas";

const photo_state = { set_name: "", products: [], uploads: {} };

const slot_key = (product_id, kind) => `${product_id}/${kind}`;
const find_product = (product_id) => photo_state.products.find((product) => product.id === product_id);
const saved_photo = (product, kind) => product.photos.find((photo) => photo.kind === kind);
const saved_skip = (product, kind) => product.skips.find((skip) => skip.kind === kind);
const slot_upload = (product_id, kind) => photo_state.uploads[slot_key(product_id, kind)];
const kind_label = (kind) => PHOTO_KINDS.find((photo_kind) => photo_kind.kind === kind).label;

// A slot is closed by a photo or by saying why it has none
const is_slot_closed = (product, kind) => Boolean(saved_photo(product, kind) || saved_skip(product, kind));
const is_product_complete = (product) => PHOTO_KINDS.every(({ kind }) => is_slot_closed(product, kind));
const complete_products = () => photo_state.products.filter(is_product_complete).length;
const saved_photo_total = () => photo_state.products.reduce((total, product) => total + product.photos.length, 0);

// Where a photo dropped on the row (not on one slot) goes: the first slot still waiting
function first_open_kind(product_id) {
  const product = find_product(product_id);
  return PHOTO_KINDS.find(({ kind }) => !is_slot_closed(product, kind) && !slot_upload(product_id, kind))?.kind;
}

function set_product_set(product_set) {
  photo_state.set_name = product_set.name;
  photo_state.products = product_set.products;
}

function start_upload(product_id, kind, file) {
  forget_upload(product_id, kind);
  photo_state.uploads[slot_key(product_id, kind)] = { status: "uploading", progress: 0, file, preview_url: URL.createObjectURL(file) };
}

function set_upload_progress(product_id, kind, progress) {
  slot_upload(product_id, kind).progress = progress;
}

function fail_upload(product_id, kind) {
  slot_upload(product_id, kind).status = "failed";
}

function finish_upload(product_id, kind, photo) {
  forget_upload(product_id, kind);
  clear_slot(product_id, kind);
  find_product(product_id).photos.push(photo);
}

function save_skip(product_id, skip) {
  clear_slot(product_id, skip.kind);
  find_product(product_id).skips.push(skip);
}

function clear_slot(product_id, kind) {
  const product = find_product(product_id);
  product.photos = product.photos.filter((photo) => photo.kind !== kind);
  product.skips = product.skips.filter((skip) => skip.kind !== kind);
}

function forget_upload(product_id, kind) {
  const upload = slot_upload(product_id, kind);
  if (upload) URL.revokeObjectURL(upload.preview_url);
  delete photo_state.uploads[slot_key(product_id, kind)];
}
