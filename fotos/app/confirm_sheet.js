/* Bottom sheet used instead of the browser's confirm(): asks before replacing a photo and lists products that share a code */
function open_photo_sheet(html) {
  select("#sheet").innerHTML = `<div class="grab-handle"></div>${html}`;
  select("#sheet").classList.add("open");
  select("#backdrop").classList.add("open");
}

function close_photo_sheet() {
  select("#sheet").classList.remove("open");
  select("#backdrop").classList.remove("open");
}

// Resolves true when the store taps the main button, false when it cancels or taps outside
function ask_confirmation({ title, text, confirm_label }) {
  open_photo_sheet(/* html */ `<h2>${escape_html(title)}</h2><p class="muted">${escape_html(text)}</p>
    <button class="pill-button" data-sheet-answer="yes">${escape_html(confirm_label)}</button>
    <button class="pill-button ghost" data-sheet-answer="no">Cancelar</button>`);
  return new Promise((resolve) => {
    const answer = (event) => {
      const button = event.target.closest("[data-sheet-answer]");
      if (!button && event.target.id !== "backdrop") return;
      document.removeEventListener("click", answer);
      close_photo_sheet();
      resolve(button?.dataset.sheetAnswer === "yes");
    };
    setTimeout(() => document.addEventListener("click", answer));
  });
}

function show_product_choices(code, products) {
  const options = products.map((product) => /* html */ `
    <button class="choice-button" data-choose-product="${escape_html(product.id)}"><b>${escape_html(product.name)}</b><small>${escape_html(product.id)} · ${escape_html(product.brand)}</small></button>`).join("");
  open_photo_sheet(`<h2>¿Cuál producto es?</h2><p class="muted">El código ${escape_html(code)} es de varios productos.</p><div class="choice-list">${options}</div>`);
}
