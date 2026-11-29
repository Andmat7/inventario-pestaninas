/* Products of the set with their saved photos, plus uploads that are running or failed
   (a failed upload keeps its file, so "Reintentar" does not ask to pick the photo again) */
const PHOTO_KINDS = [
  { kind: "box", label: "Empacada" },
  { kind: "store", label: "En tienda" },
];
const SET_ID = "pestaninas";

const photo_state = { set_name: "", products: [], uploads: {} };

const slot_key = (product_id, kind) => `${product_id}/${kind}`;
const find_product = (product_id) => photo_state.products.find((product) => product.id === product_id);
const saved_photo = (product, kind) => product.photos.find((photo) => photo.kind === kind);
const slot_upload = (product_id, kind) => photo_state.uploads[slot_key(product_id, kind)];
const kind_label = (kind) => PHOTO_KINDS.find((photo_kind) => photo_kind.kind === kind).label;

const is_product_complete = (product) => PHOTO_KINDS.every(({ kind }) => saved_photo(product, kind));
const complete_products = () => photo_state.products.filter(is_product_complete).length;
const saved_photo_total = () => photo_state.products.reduce((total, product) => total + product.photos.length, 0);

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
  const product = find_product(product_id);
  product.photos = [...product.photos.filter((saved) => saved.kind !== kind), photo];
}

function remove_saved_photo(product_id, kind) {
  const product = find_product(product_id);
  product.photos = product.photos.filter((photo) => photo.kind !== kind);
}

function forget_upload(product_id, kind) {
  const upload = slot_upload(product_id, kind);
  if (upload) URL.revokeObjectURL(upload.preview_url);
  delete photo_state.uploads[slot_key(product_id, kind)];
}
