/* Remembers which brand groups are folded so a long list can be closed down to its brand titles */
const folded_brands = new Set();

function toggle_brand(brand) {
  if (folded_brands.has(brand)) folded_brands.delete(brand);
  else folded_brands.add(brand);
}

function toggle_all_brands(brands) {
  const fold = brands.some((brand) => !folded_brands.has(brand));
  brands.forEach((brand) => (fold ? folded_brands.add(brand) : folded_brands.delete(brand)));
}

const open_brand = (brand) => folded_brands.delete(brand);

// While searching, every match stays visible so a result is never hidden inside a folded brand
const is_brand_open = (brand, query) => Boolean(query) || !folded_brands.has(brand);

const are_all_folded = (brands) => brands.length > 0 && brands.every((brand) => folded_brands.has(brand));
