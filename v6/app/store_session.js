/* The store comes from the login; tapping its name offers to leave, which is how another store takes the phone.
   Named like the v3 welcome because the shared send sheet calls show_welcome() */
function show_welcome() {
  open_sheet(/* html */ `<h2>${escape_html(store_name)}</h2>
    <p class="muted">Tu sesión dura hasta la medianoche. El conteo queda guardado en el celular y en el servidor.</p>
    <button class="pill-button ghost" id="logout">${ICONS.logout}Salir y cambiar de tienda</button>`);
  select("#logout").onclick = logout;
}
