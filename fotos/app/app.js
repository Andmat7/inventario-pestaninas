/* Starts the photo upload mockup: each slot opens the phone's camera or gallery */
let pending_slot = null;

function start_app() {
  paint_icon_placeholders();
  bind_events();
  render();
}

function bind_events() {
  select("#photo-picker").addEventListener("change", handle_photo_picked);
  select("#save").onclick = handle_save;
  document.addEventListener("click", handle_document_click);
}

function handle_document_click(event) {
  const filter_button = event.target.closest("[data-filter]");
  if (filter_button) return set_filter(filter_button.dataset.filter);
  const remove_button = event.target.closest("[data-remove]");
  if (remove_button) return handle_remove(remove_button.dataset);
  const pick_button = event.target.closest("[data-pick]");
  if (pick_button) open_photo_picker(pick_button.dataset);
}

function open_photo_picker({ code, kind }) {
  pending_slot = { code, kind };
  const picker = select("#photo-picker");
  picker.value = "";
  picker.click();
}

function handle_photo_picked(event) {
  const file = event.target.files[0];
  if (!file || !pending_slot) return;
  try {
    pick_photo(pending_slot.code, pending_slot.kind, file);
    show_toast(`Foto lista para ${pending_slot.code}`);
  } catch (error) {
    show_toast(error.message);
  }
  pending_slot = null;
  render();
}

function handle_remove({ code, kind }) {
  remove_photo(code, kind);
  render();
}

// Mockup: there is no server yet, so saving only confirms what would be uploaded
function handle_save() {
  const total = picked_photo_total();
  show_toast(total ? `Mockup: se subirían ${total} fotos` : "Primero elige alguna foto");
}

start_app();
