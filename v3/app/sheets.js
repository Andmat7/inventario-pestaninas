/* Bottom sheets: product detail, send report, reset and thanks */
const QUICK_COUNTS = [0, 1, 2, 3, 4, 5, 6];

function open_sheet(html) {
  const sheet = select("#sheet");
  sheet.innerHTML = '<div class="grab-handle"></div>' + html;
  sheet.scrollTop = 0;
  sheet.classList.add("open");
  select("#backdrop").classList.add("open");
}

function close_sheet() {
  select("#sheet").classList.remove("open");
  select("#backdrop").classList.remove("open");
}

/* ---------- Product detail ---------- */
// Units with the barcode printed and units that still need a label are counted apart
const DETAIL_HINTS = { labeled: "Ya tienen el código de barras impreso", unlabeled: "Necesitan etiqueta impresa" };

function open_product_detail(code) {
  const product = PRODUCTS.find((item) => item.code === code);
  if (!product) return;
  const detail = { product, units: { labeled: mode_count(code, "labeled"), unlabeled: mode_count(code, "unlabeled") } };
  open_sheet(detail_template(product));
  paint_detail(detail);
  bind_detail_controls(detail);
  bind_detail_gallery(product);
}

function detail_template(product) {
  const code = escape_html(product.code), stock = EXPECTED_STOCK[product.code];
  return `<div class="detail-top"><button class="icon-button" id="detail-back" aria-label="Volver">${ICONS.chevron_left}</button><button class="icon-button" style="color:var(--brand)" aria-label="Marca">${ICONS.heart}</button></div>
    <div class="gallery">
      <div class="gallery-main">${photo_tag(product, "store", "gallery-main")}</div>
      <div class="thumbnails">
        <button class="active" data-kind="store" title="En la tienda">${photo_tag(product, "store")}</button>
        <button data-kind="box" title="Empacada">${photo_tag(product, "box")}</button>
      </div>
    </div>
    <div class="dots" style="margin-top:10px"><i class="active" id="gallery-dot-store"></i><i id="gallery-dot-box"></i></div>
    <div class="detail-name">${escape_html(product.name)}</div>
    <div class="rating">${ICONS.star}<b>${escape_html(product.brand)}</b>(${escape_html(product.barcode)})</div>
    <div class="price"><b>${code}</b>${stock != null ? `<s>Stock ${stock}</s>` : ""}<em id="detail-state"></em></div>
    <div id="detail-counters">${detail_counter("labeled")}${detail_counter("unlabeled")}</div>
    <div class="description"><h4>Detalle</h4><p>Marca ${escape_html(product.brand)} · código ${code} · código de barras ${escape_html(product.barcode)}. Toca las miniaturas para ver la foto empacada y en la tienda.</p></div>
    <button class="pill-button" id="detail-save">Guardar conteo ${ICONS.arrow}</button>`;
}

const detail_counter = (mode) => `<div data-mode="${mode}">
    <div class="label-row"><b>${COUNT_LABELS[mode]}</b><small>${DETAIL_HINTS[mode]}</small></div>
    <div class="options" data-quick-options></div>
    <div class="stepper"><span>Otra cantidad</span>
      <button class="minus" data-detail-step="-1" aria-label="Restar ${COUNT_LABELS[mode]}">−</button>
      <input type="number" inputmode="numeric" min="0" placeholder="–" data-detail-input aria-label="${COUNT_LABELS[mode]}">
      <button class="plus" data-detail-step="1" aria-label="Sumar ${COUNT_LABELS[mode]}">+</button></div>
  </div>`;

function paint_detail({ units }) {
  Object.entries(units).forEach(([mode, mode_units]) => paint_detail_counter(mode, mode_units));
  const counted = Object.values(units).some((mode_units) => mode_units != null);
  const total = Object.values(units).reduce((sum, mode_units) => sum + (mode_units ?? 0), 0);
  const state = select("#detail-state");
  state.className = counted ? "success" : "";
  state.textContent = counted ? `✓ Total ${total}` : "Sin contar";
}

function paint_detail_counter(mode, units) {
  const section = select(`#detail-counters [data-mode="${mode}"]`);
  const extra_option = units != null && units > QUICK_COUNTS.length - 1 ? quick_count_button(units, units) : "";
  section.querySelector("[data-quick-options]").innerHTML = QUICK_COUNTS.map((value) => quick_count_button(value, units)).join("") + extra_option;
  const input = section.querySelector("[data-detail-input]");
  if (document.activeElement !== input) input.value = units ?? "";
}

const quick_count_button = (value, units) => `<button class="option ${units === value ? "active" : ""}" data-quick-count="${value}">${value}</button>`;

function bind_detail_controls(detail) {
  const counters = select("#detail-counters");
  counters.onclick = (event) => handle_detail_click(event, detail);
  counters.oninput = (event) => {
    const mode = event.target.closest("[data-mode]").dataset.mode, typed = event.target.value;
    update_detail(detail, mode, typed === "" ? undefined : Math.max(0, parseInt(typed) || 0));
  };
  select("#detail-back").onclick = close_sheet;
  select("#detail-save").onclick = () => save_detail(detail);
}

function handle_detail_click(event, detail) {
  const mode = event.target.closest("[data-mode]")?.dataset.mode, current = detail.units[mode];
  const option = event.target.closest("[data-quick-count]");
  if (option) return update_detail(detail, mode, Number(option.dataset.quickCount));
  const step_button = event.target.closest("[data-detail-step]");
  if (step_button) update_detail(detail, mode, Math.max(0, (current ?? 0) + Number(step_button.dataset.detailStep)));
}

function update_detail(detail, mode, units) {
  detail.units[mode] = units;
  paint_detail(detail);
}

function save_detail({ product, units }) {
  Object.entries(units).forEach(([mode, mode_units]) => set_product_count(product.code, mode_units, mode));
  close_sheet();
  render();
  show_toast(is_product_counted(product.code) ? `${product.code}: ${product_units(product.code)}` : "Sin cambios");
}

function bind_detail_gallery(product) {
  select_all(".thumbnails button").forEach((thumbnail) => {
    thumbnail.onclick = () => show_gallery_photo(product, thumbnail);
  });
}

function show_gallery_photo(product, thumbnail) {
  const kind = thumbnail.dataset.kind, main_photo = select("#gallery-main");
  select_all(".thumbnails button").forEach((button) => button.classList.toggle("active", button === thumbnail));
  delete main_photo.dataset.fallback;
  main_photo.onerror = () => handle_photo_error(main_photo);
  main_photo.dataset.kind = kind;
  main_photo.src = photo_url(product, kind);
  select("#gallery-dot-store").classList.toggle("active", kind === "store");
  select("#gallery-dot-box").classList.toggle("active", kind === "box");
}

/* ---------- Send report ---------- */
function open_send_sheet() {
  if (!store_name) return show_welcome();
  const report = build_report_text();
  open_sheet(send_template(report, pending_products()));
  bind_send_actions(report);
}

function send_template(report, pending) {
  const date = new Date().toLocaleDateString("es-CO", { day: "numeric", month: "long" });
  const warning = pending ? `<div class="warning">⚠️ Faltan <b>${pending}</b> referencias por contar. Se enviarán como "SIN CONTAR".</div>` : "";
  const share_button = navigator.share ? `<button class="pill-button" id="send-share">${ICONS.share}Compartir…</button>` : "";
  return `<h2>Enviar conteo de hoy</h2><p class="muted">${escape_html(store_name)} · ${date}</p>
    ${warning}
    <div class="preview">${escape_html(report)}</div>
    <button class="pill-button whatsapp" id="send-whatsapp">${ICONS.send}Enviar por WhatsApp</button>
    ${share_button}
    <button class="pill-button ghost" id="send-copy">${ICONS.copy}Copiar texto</button>
    <button class="pill-button ghost" id="send-csv">${ICONS.download}Descargar CSV</button>`;
}

function bind_send_actions(report) {
  select("#send-whatsapp").onclick = () => {
    // api.whatsapp.com directly: the wa.me redirect turns the report's emojis into "�"
    window.open("https://api.whatsapp.com/send?text=" + encodeURIComponent(report), "_blank");
    confirm_sent();
  };
  if (navigator.share) select("#send-share").onclick = () => share_report(report);
  select("#send-copy").onclick = () => copy_report(report);
  select("#send-csv").onclick = () => { download_csv(); show_toast("CSV descargado"); };
}

async function share_report(report) {
  try {
    await navigator.share({ title: "Conteo pestañinas " + store_name, text: report });
    confirm_sent();
  } catch (error) {
    if (error.name !== "AbortError") show_toast("No se pudo compartir");
  }
}

async function copy_report(report) {
  try {
    await navigator.clipboard.writeText(report);
    show_toast("Copiado ✓");
  } catch (error) {
    show_toast("No se pudo copiar");
  }
}

function confirm_sent() {
  mark_count_sent();
  render();
  open_sheet(`<div class="thanks"><div class="icon-circle">${ICONS.heart}</div>
    <h2>¡Gracias, ${escape_html(store_name)}!</h2>
    <p class="muted">Tu conteo de hoy quedó enviado.<br><b style="color:var(--ink)">${counted_products()} referencias · ${total_units()} unidades</b></p>
    <button class="pill-button" id="thanks-done">Listo ${ICONS.arrow}</button></div>`);
  select("#thanks-done").onclick = close_sheet;
}

/* ---------- Reset ---------- */
function open_reset_sheet() {
  open_sheet(`<h2>Reiniciar conteo de hoy</h2><p class="muted">Esto cambia el conteo de ${escape_html(store_name || "esta tienda")} de hoy.</p>
    <div class="menu">
      <button id="reset-clear"><span class="icon-circle">${ICONS.reset}</span><span>Borrar todo<small>Todas las referencias vuelven a "sin contar"</small></span></button>
      <button id="reset-zero"><span class="icon-circle">${ICONS.zero}</span><span>Poner todo en cero<small>Marca todas las referencias como contadas con 0</small></span></button>
    </div>
    <button class="pill-button ghost" id="reset-cancel" style="margin-top:6px">Cancelar</button>`);
  select("#reset-clear").onclick = () => finish_reset(clear_all_counts, "Conteo borrado");
  select("#reset-zero").onclick = () => finish_reset(set_all_counts_to_zero, "Todo en 0");
  select("#reset-cancel").onclick = close_sheet;
}

function finish_reset(reset_counts, message) {
  reset_counts();
  close_sheet();
  render();
  show_toast(message);
}
