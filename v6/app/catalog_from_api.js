/* The count's catalog comes from the API (products and photos of the set); a copy stays on the phone so counting works without signal.
   Keeps the globals of v3/app/catalog.js so the shared count, report and sheets code works unchanged */
const SET_ID = "pestaninas";
const CATALOG_CACHE_KEY = `difer_catalog_${SET_ID}`;

const PRODUCTS = [];
const PRODUCT_PHOTOS = {};
const DEFAULT_PHOTOS = { box: "img/empacada.jpg", store: "img/imagen_tienda.jpg" };
// The shared v3 detail shows two photos: "box" (packed) and "store" (as seen out of the package)
const V3_PHOTO_KINDS = { wrapped: "box", unwrapped: "store" };
// Expected stock is zero for every product for now, so the detail sheet shows no expected amount
const EXPECTED_STOCK = {};

async function load_catalog() {
  let product_set;
  try {
    product_set = await api_request("GET", `/api/product-sets/${SET_ID}`);
    localStorage.setItem(CATALOG_CACHE_KEY, JSON.stringify(product_set));
  } catch (error) {
    if (!is_offline_error(error)) throw error;
    product_set = JSON.parse(localStorage.getItem(CATALOG_CACHE_KEY) || '{"products":[]}');
  }
  product_set.products.forEach(add_product);
}

// "code" is the internal id (DF0001): counts, reports and the server all use it
function add_product(product) {
  PRODUCTS.push({ code: product.id, barcode: product.barcodes[0] ?? "", barcodes: product.barcodes, legacy_code: product.legacy_code, name: product.name, brand: product.brand });
  product.photos.filter((photo) => V3_PHOTO_KINDS[photo.kind]).forEach((photo) => ((PRODUCT_PHOTOS[product.id] ??= {})[V3_PHOTO_KINDS[photo.kind]] = photo.url));
}
