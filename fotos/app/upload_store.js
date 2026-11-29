/* Photos picked in this session, kept in memory only because the page is a mockup with no server */
const PHOTO_KINDS = [
  { kind: "box", label: "Empacada" },
  { kind: "store", label: "En tienda" },
];

const picked_photos = {};

function pick_photo(code, kind, file) {
  if (!file.type.startsWith("image/")) throw new TypeError(`"${file.name}" no es una imagen`);
  remove_photo(code, kind);
  picked_photos[code] = { ...picked_photos[code], [kind]: URL.createObjectURL(file) };
}

function remove_photo(code, kind) {
  const url = picked_photos[code]?.[kind];
  if (!url) return;
  URL.revokeObjectURL(url);
  delete picked_photos[code][kind];
}

const picked_photo_url = (code, kind) => picked_photos[code]?.[kind];

const is_product_complete = (product) => PHOTO_KINDS.every(({ kind }) => picked_photo_url(product.code, kind));

const complete_products = () => PRODUCTS.filter(is_product_complete).length;

const picked_photo_total = () => Object.values(picked_photos).reduce((total, photos) => total + Object.keys(photos).length, 0);
