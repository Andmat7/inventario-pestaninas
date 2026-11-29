/* Big photo sheet: lets the store confirm which product it is counting, and count it right there */
function open_photo_viewer(code) {
  const product = PRODUCTS.find((item) => item.code === code);
  if (!product) return;
  open_sheet(photo_viewer_template(product));
  render_viewer_count();
  select("#viewer-switch").onclick = (event) => {
    const option = event.target.closest("[data-photo-kind]");
    if (option) show_viewer_photo(product, option);
  };
  select("#viewer-done").onclick = close_sheet;
}

function photo_viewer_template(product) {
  const code = escape_html(product.code);
  return `<div class="viewer-photo">${photo_image(product, "box", "viewer-main")}</div>
    <div class="options viewer-switch" id="viewer-switch">
      <button class="option active" data-photo-kind="box">Empacada</button>
      <button class="option" data-photo-kind="store">En la tienda</button>
    </div>
    <div class="detail-name">${escape_html(product.name)}</div>
    <p class="muted"><b style="color:var(--brand-ink)">${code}</b> · ${escape_html(product.brand)} · ${escape_html(product.barcode)}</p>
    <div class="row-counter viewer-counter" data-viewer-code="${code}">
      <button class="minus" data-step="-1" data-code="${code}" aria-label="Restar">−</button>
      <input type="number" inputmode="numeric" min="0" placeholder="–" id="viewer-count" data-count-input="${code}" enterkeyhint="done" aria-label="Cantidad">
      <button class="plus" data-step="1" data-code="${code}" aria-label="Sumar">+</button>
    </div>
    <button class="pill-button" id="viewer-done">Listo ${ICONS.check}</button>`;
}

function show_viewer_photo(product, option) {
  select_all("[data-photo-kind]").forEach((button) => button.classList.toggle("active", button === option));
  select("#viewer-main").outerHTML = photo_image(product, option.dataset.photoKind, "viewer-main");
}

// Called on every render so the sheet counter follows the − / + taps
function render_viewer_count() {
  const input = select("#viewer-count");
  if (input && document.activeElement !== input) input.value = daily_count.counts[input.dataset.countInput] ?? "";
}

function save_viewer_count(code, value) {
  set_product_count(code, value);
  close_sheet();
  render();
  show_toast(`${code}: ${daily_count.counts[code] ?? "sin contar"}`);
}
