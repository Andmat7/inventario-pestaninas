/* Store picker sheet: replaces the v3 welcome screen so counting starts right away */
// Named like the v3 welcome so the shared send sheet can ask for a store the same way
function show_welcome() {
  open_sheet(store_picker_template());
  select("#store-options").onclick = (event) => {
    const option = event.target.closest("[data-store]");
    if (option) choose_store(option.dataset.store);
  };
  select("#store-other").onkeydown = (event) => {
    if (event.key === "Enter") choose_typed_store();
  };
  select("#store-start").onclick = choose_typed_store;
}

function store_picker_template() {
  const options = STORES.map((store) => `<button class="option ${store === store_name ? "active" : ""}" data-store="${escape_html(store)}">${escape_html(store)}</button>`).join("");
  return `<h2>¿Qué tienda está contando?</h2><p class="muted">Toca tu tienda para empezar.</p>
    <div class="options" id="store-options">${options}</div>
    <input class="field" id="store-other" placeholder="Otra tienda…" autocomplete="off" enterkeyhint="go">
    <button class="pill-button" id="store-start">Empezar ${ICONS.arrow}</button>`;
}

function choose_typed_store() {
  const typed_store = select("#store-other").value.trim();
  if (!typed_store) return show_toast("Elige o escribe una tienda");
  choose_store(typed_store);
}

function choose_store(name) {
  select_store(name);
  close_sheet();
  render();
  show_toast(`Hola ${name} 👋`);
}
