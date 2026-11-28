/* Today's count for the selected store, saved in localStorage */
// Storage keys and the saved shape ({ counts, sentAt, updatedAt }) are kept from earlier versions so saved counts survive
const STORE_NAME_KEY = "pest_tienda";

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

function set_product_count(code, value) {
  if (value == null || value === "") delete daily_count.counts[code];
  else daily_count.counts[code] = Math.max(0, parseInt(value) || 0);
  daily_count.sentAt = null;
  save_daily_count();
}

function step_product_count(code, step) {
  const current = daily_count.counts[code];
  const next = current == null ? (step > 0 ? 1 : 0) : Math.max(0, current + step);
  set_product_count(code, next);
}

function clear_all_counts() {
  daily_count.counts = {};
  daily_count.sentAt = null;
  save_daily_count();
}

function set_all_counts_to_zero() {
  PRODUCTS.forEach((product) => (daily_count.counts[product.code] = 0));
  daily_count.sentAt = null;
  save_daily_count();
}

function mark_count_sent() {
  daily_count.sentAt = Date.now();
  save_daily_count();
}

function find_product_by_scan(scanned_code) {
  const code = strip_leading_zeros(scanned_code);
  return PRODUCTS.find((product) => strip_leading_zeros(product.barcode) === code || product.code === code.toUpperCase());
}

const counted_products = () => Object.keys(daily_count.counts).length;
const pending_products = () => PRODUCTS.filter((product) => daily_count.counts[product.code] == null).length;
const total_units = () => Object.values(daily_count.counts).reduce((sum, units) => sum + units, 0);

function today_iso() {
  const date = new Date();
  const pad = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function daily_count_key() {
  return `pest_conteo_v1_${normalize_text(store_name)}_${today_iso()}`;
}

function load_daily_count() {
  return JSON.parse(localStorage.getItem(daily_count_key()) || "null") || { counts: {}, sentAt: null };
}

function save_daily_count() {
  daily_count.updatedAt = Date.now();
  localStorage.setItem(daily_count_key(), JSON.stringify(daily_count));
}
