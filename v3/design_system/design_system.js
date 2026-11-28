/* Fills the design system page and makes its sample components respond to taps */
const TOKENS = [
  ["--background", "Fondo"], ["--card", "Tarjeta"], ["--ink", "Texto"], ["--muted", "Texto suave"], ["--line", "Línea"],
  ["--brand", "Marca"], ["--brand-2", "Marca 2"], ["--brand-ink", "Marca (texto)"], ["--soft", "Rosa suave"], ["--soft-2", "Rosa suave 2"],
  ["--success", "Listo"], ["--gradient", "Degradado"], ["--background-2", "Fondo 2"], ["--card-2", "Tarjeta 2"],
  ["--pill", "Píldora"], ["--brand-light", "Marca clara"], ["--call-to-action", "Botón noche"],
];
const SAMPLE_BRANDS = [["Todas", "list"], ["Esika", "sparkle"], ["Cyzone", "star"], ["Lbel", "drop"], ["Yanbal", "gem"], ["Maquillaje", "brush"], ["Sin contar (7)", "hourglass"]];
const SAMPLE_PRODUCTS = [
  { code: "P1532", name: "Mascara De Pestañas Magnetic Lash", brand: "Cyzone", barcode: "200118939", units: null },
  { code: "P1130", name: "Mega Full Volume 4D Máscara de Pestañas", brand: "Esika", barcode: "200121137", units: 3 },
];

const find = (selector) => document.querySelector(selector);

function start_showcase() {
  find("#icon-gallery").innerHTML = Object.keys(ICONS).map((name) => `<div class="icon-cell">${ICONS[name]}<span class="token-name">${name}</span></div>`).join("");
  find("#sample-categories").innerHTML = SAMPLE_BRANDS.map(sample_category).join("");
  find("#sample-products").innerHTML = SAMPLE_PRODUCTS.map(sample_product).join("");
  paint_icon_placeholders();
  paint_theme_details();
  document.addEventListener("themechange", paint_theme_details);
  document.addEventListener("click", handle_sample_click);
  document.addEventListener("input", (event) => sync_sample_product(event.target.closest("[data-counter]")));
}

// Colors are read from the live CSS variables so they always match the current theme
function paint_theme_details() {
  const styles = getComputedStyle(document.documentElement);
  find("#swatches").innerHTML = TOKENS.map(([variable, label]) => swatch(variable, label, styles.getPropertyValue(variable).trim())).join("");
  find("#font-name").textContent = styles.getPropertyValue("--font").split(",")[0].replace(/["']/g, "").trim();
  find("#theme-name").textContent = is_night_mode() ? "noche (violeta)" : "día (rosa)";
}

const swatch = (variable, label, value) => `<div class="swatch ${value ? "" : "unavailable"}"><i style="background:var(${variable})"></i>
  <div><b>${label}</b><span class="token-name">${variable}</span><span class="token-name">${value || "solo modo noche"}</span></div></div>`;

const sample_category = ([label, icon], index) => `<button class="category ${index ? "" : "active"}"><span class="icon-circle">${ICONS[icon]}</span>${label}</button>`;

function sample_product({ code, name, brand, barcode, units }) {
  const done = units != null;
  return `<div class="product-card ${done ? "done" : ""}">
    <div class="photo"><img src="img/imagen_tienda.jpg" alt="" onerror="this.style.visibility='hidden'"><span class="status-icon">${done ? ICONS.check : ICONS.plus}</span><span class="badge">${brand}</span></div>
    <div class="name">${name}</div><div class="codes"><b>${code}</b><small>${barcode}</small></div>
    <div class="mini-counter" data-counter><button class="minus" data-step="-1">−</button><input type="number" inputmode="numeric" min="0" placeholder="0" value="${units ?? ""}"><button class="plus" data-step="1">+</button></div>
  </div>`;
}

function handle_sample_click(event) {
  const option = event.target.closest("[data-group] .option");
  if (option) return activate_only(option, ".option");
  const category = event.target.closest(".category");
  if (category) return activate_only(category, ".category");
  const step_button = event.target.closest("[data-step]");
  if (step_button) return step_sample_counter(step_button);
  if (event.target.closest("#try-toast")) show_toast("P1532: 4 ✓");
}

function activate_only(chosen, sibling_selector) {
  chosen.parentNode.querySelectorAll(sibling_selector).forEach((item) => item.classList.toggle("active", item === chosen));
}

function step_sample_counter(step_button) {
  const counter = step_button.closest("[data-counter]"), input = counter.querySelector("input");
  const step = Number(step_button.dataset.step);
  input.value = input.value === "" ? (step > 0 ? 1 : 0) : Math.max(0, Number(input.value) + step);
  sync_sample_product(counter);
}

function sync_sample_product(counter) {
  const card = counter?.closest(".product-card");
  if (!card) return;
  const done = counter.querySelector("input").value !== "";
  card.classList.toggle("done", done);
  card.querySelector(".status-icon").innerHTML = done ? ICONS.check : ICONS.plus;
}

start_showcase();
