/* Product photos: own photo → default photo → drawn placeholder */
const photo_url = (product, kind) => PRODUCT_PHOTOS[product.code]?.[kind] || DEFAULT_PHOTOS[kind];

function photo_tag(product, kind, id) {
  const id_attribute = id ? `id="${id}"` : "";
  return `<img ${id_attribute} loading="lazy" alt="${escape_html(product.name)}" src="${photo_url(product, kind)}" data-code="${escape_html(product.code)}" data-kind="${kind}" onerror="handle_photo_error(this)">`;
}

function handle_photo_error(image) {
  if (!image.dataset.fallback) {
    image.dataset.fallback = "default";
    image.src = DEFAULT_PHOTOS[image.dataset.kind];
    return;
  }
  image.onerror = null;
  image.src = placeholder_photo(image.dataset.code, image.dataset.kind);
}

function placeholder_photo(code, kind) {
  const color = "#d6438f";
  const drawing = kind === "box"
    ? `<path d="M28 38 L50 28 L72 38 L72 70 L50 80 L28 70 Z" fill="${color}" opacity=".9"/><path d="M28 38 L50 48 L72 38 M50 48 L50 80" stroke="#fff" stroke-width="2" fill="none" opacity=".7"/>`
    : `<rect x="44" y="18" width="12" height="20" rx="3" fill="#2b1a22"/><rect x="41" y="36" width="18" height="44" rx="6" fill="${color}"/>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#fce9f3"/>${drawing}<text x="50" y="94" font-family="system-ui,sans-serif" font-size="9" font-weight="700" text-anchor="middle" fill="${color}">${code}</text></svg>`;
  return "data:image/svg+xml," + encodeURIComponent(svg);
}
