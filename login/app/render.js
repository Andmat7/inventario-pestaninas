/* Login templates: store list, PIN keypad and the welcome once inside */
const PIN_LENGTH = 4;
const KEYPAD_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "delete"];

const select = (selector) => document.querySelector(selector);
const escape_html = (text) => String(text ?? "").replace(/[&<>"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[character]);

const STEP_TEMPLATES = { stores: stores_template, pin: pin_template, welcome: welcome_template };

function render_login() {
  select("#login-screen").innerHTML = STEP_TEMPLATES[login_state.step]();
}

function stores_template() {
  const store_buttons = login_state.stores.map((store) => /* html */ `
    <button class="store-button" data-store="${escape_html(store.id)}">
      <span class="store-icon">${ICONS.pin}</span><b>${escape_html(store.name)}</b>${is_store_locked(store.id) ? ICONS.lock : ICONS.arrow}
    </button>`).join("");
  return /* html */ `
    <h1 class="login-title">¿Qué tienda <span>eres?</span></h1>
    <p class="login-text">Elige tu tienda y escribe el PIN de hoy.</p>
    ${notice_template()}
    <div class="store-list">${store_buttons}</div>
    ${LOGIN_HINT_HTML}`;
}

function pin_template() {
  const locked = is_store_locked(login_state.store.id);
  return /* html */ `
    <button class="compare-button" data-back>${ICONS.chevron_left}Tiendas</button>
    <h1 class="login-title">Hola <span>${escape_html(login_state.store.name)}</span></h1>
    <p class="login-text">${locked ? "Esta tienda está bloqueada por ahora." : "Escribe el PIN de hoy."}</p>
    <div class="pin-boxes ${login_state.shake ? "shake" : ""}" aria-label="PIN, ${login_state.pin.length} de ${PIN_LENGTH} números">${pin_boxes_template()}</div>
    ${notice_template()}
    <div class="keypad ${locked || login_state.busy ? "disabled" : ""}">${KEYPAD_KEYS.map(keypad_key_template).join("")}</div>`;
}

const notice_template = () => login_state.notice ? `<p class="warning login-notice" role="alert">${escape_html(login_state.notice)}</p>` : "";

const pin_boxes_template = () => Array.from({ length: PIN_LENGTH }, (_, position) => `<i class="${position < login_state.pin.length ? "filled" : ""}"></i>`).join("");

function keypad_key_template(key) {
  if (!key) return "<span></span>";
  if (key === "delete") return `<button class="key key-delete" data-delete aria-label="Borrar">${ICONS.backspace}</button>`;
  return `<button class="key" data-digit="${key}">${key}</button>`;
}

function welcome_template() {
  return /* html */ `
    <h1 class="login-title">Hola <span>${escape_html(login_state.session.store.name)}</span> 👋</h1>
    <p class="login-text">Tu sesión dura hasta la medianoche. Mañana pide el PIN nuevo.</p>
    <div class="store-list">
      <a class="store-button" href="inventario_pestaninas_v6.html"><span class="store-icon">${ICONS.list}</span><b>Contar pestañinas</b>${ICONS.arrow}</a>
      <a class="store-button" href="subir_fotos.html"><span class="store-icon">${ICONS.camera}</span><b>Subir fotos</b>${ICONS.arrow}</a>
    </div>
    <button class="pill-button ghost" data-logout>${ICONS.logout}Salir</button>`;
}
