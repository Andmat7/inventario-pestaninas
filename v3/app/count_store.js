/* Today's count for the selected store, saved in localStorage */
// Storage keys and the saved shape ({ counts, sentAt, updatedAt }) are kept from earlier versions so saved counts survive;
// `counts` holds units with a printed barcode and `unlabeled` the units that still need a label printed
const STORE_NAME_KEY = "pest_tienda";
const COUNT_FIELDS = { labeled: "counts", unlabeled: "unlabeled" };
const COUNT_LABELS = { labeled: "Con código", unlabeled: "Sin código" };

const normalize_text = (text) => String(text || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const strip_leading_zeros = (code) => String(code).replace(/^0+/, "");

let store_name = read_initial_store_name();
let daily_count = load_daily_count();

function read_initial_store_name() {
  const store_from_url = new URLSearchParams(location.search).get("tienda");
  if (store_from_url) localStorage.setItem(STORE_NAME_KEY, store_from_url);
  return localStorage.getItem(STORE_NAME_KEY) || "";
}

function select_store(name) {
  store_name = name;
  localStorage.setItem(STORE_NAME_KEY, name);
  daily_count = load_daily_count();
}

function set_product_count(code, value, mode = "labeled") {
  const counts = daily_count[COUNT_FIELDS[mode]];
  if (value == null || value === "") delete counts[code];
  else counts[code] = Math.max(0, parseInt(value) || 0);
  daily_count.sentAt = null;
  save_daily_count();
}

function step_product_count(code, step, mode = "labeled") {
  const current = mode_count(code, mode);
  const next = current == null ? (step > 0 ? 1 : 0) : Math.max(0, current + step);
  set_product_count(code, next, mode);
}

function clear_all_counts() {
  daily_count.counts = {};
  daily_count.unlabeled = {};
  daily_count.sentAt = null;
  save_daily_count();
}

function set_all_counts_to_zero() {
  PRODUCTS.forEach((product) => (daily_count.counts[product.code] = 0));
  daily_count.unlabeled = {};
  daily_count.sentAt = null;
  save_daily_count();
}

function mark_count_sent() {
  daily_count.sentAt = Date.now();
  save_daily_count();
}

function find_product_by_scan(scanned_code) {
  const code = strip_leading_zeros(scanned_code);
  const upper_code = code.toUpperCase();
  // Products from the API may have several barcodes and an old code; the v3 catalog only has one barcode
  const matches_barcode = (product) => (product.barcodes ?? [product.barcode]).some((barcode) => strip_leading_zeros(barcode) === code);
  return PRODUCTS.find((product) => matches_barcode(product) || product.code === upper_code || product.legacy_code === upper_code);
}

const mode_count = (code, mode = "labeled") => daily_count[COUNT_FIELDS[mode]][code];
const is_product_counted = (code) => mode_count(code, "labeled") != null || mode_count(code, "unlabeled") != null;
const product_units = (code) => (mode_count(code, "labeled") ?? 0) + (mode_count(code, "unlabeled") ?? 0);
const sum_units = (counts) => Object.values(counts).reduce((sum, units) => sum + units, 0);

const counted_products = () => PRODUCTS.filter((product) => is_product_counted(product.code)).length;
const pending_products = () => PRODUCTS.length - counted_products();
const total_units = () => sum_units(daily_count.counts) + sum_units(daily_count.unlabeled);
const labels_to_print = () => sum_units(daily_count.unlabeled);

function today_iso() {
  const date = new Date();
  const pad = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function daily_count_key() {
  return `pest_conteo_v1_${normalize_text(store_name)}_${today_iso()}`;
}

function load_daily_count() {
  const saved = JSON.parse(localStorage.getItem(daily_count_key()) || "null");
  return { counts: {}, unlabeled: {}, sentAt: null, ...saved };
}

function save_daily_count() {
  daily_count.updatedAt = Date.now();
  localStorage.setItem(daily_count_key(), JSON.stringify(daily_count));
  // v6 listens to send the count to the server; v3 ignores it
  document.dispatchEvent(new Event("countchange"));
}
