/* Login: pick the store, type today's PIN on the keypad, land on the welcome */
const REASON_NOTICES = { sesion_terminada: "Tu sesión terminó. Inicia sesión de nuevo" };

const login_state = { step: "stores", stores: [], store: undefined, pin: "", notice: undefined, shake: false, busy: false, session: undefined, locks: {} };

async function start_app() {
  bind_events();
  const saved_session = read_saved_session();
  if (saved_session) return enter_with(saved_session);
  login_state.notice = REASON_NOTICES[new URLSearchParams(location.search).get("motivo")];
  await load_stores();
}

async function load_stores() {
  try {
    login_state.stores = await fetch_stores();
  } catch (error) {
    login_state.notice = "No se pudo cargar la lista de tiendas. Revisa la señal y recarga la página";
  }
  render_login();
}

function bind_events() {
  document.addEventListener("click", handle_click);
  document.addEventListener("keydown", handle_key);
}

function handle_click(event) {
  const target = event.target.closest("[data-store],[data-digit],[data-delete],[data-back],[data-logout]");
  if (!target) return;
  if (target.dataset.store) open_pin_step(target.dataset.store);
  else if (target.dataset.digit) type_digit(target.dataset.digit);
  else if ("delete" in target.dataset) delete_digit();
  else if ("back" in target.dataset) show_step("stores");
  else if ("logout" in target.dataset) leave();
}

// A physical keyboard also works, for testing on a computer
function handle_key(event) {
  if (login_state.step !== "pin") return;
  if (/^\d$/.test(event.key)) type_digit(event.key);
  else if (event.key === "Backspace") delete_digit();
}

// Known from the server's 423 answer: { until (ms), message }
const is_store_locked = (store_id) => (login_state.locks[store_id]?.until ?? 0) > Date.now();

function open_pin_step(store_id) {
  login_state.store = login_state.stores.find((store) => store.id === store_id);
  login_state.notice = is_store_locked(store_id) ? login_state.locks[store_id].message : undefined;
  show_step("pin", { keep_notice: true });
}

function type_digit(digit) {
  if (login_state.busy || is_store_locked(login_state.store.id) || login_state.pin.length >= PIN_LENGTH) return;
  login_state.pin += digit;
  login_state.shake = false;
  render_login();
  if (login_state.pin.length === PIN_LENGTH) submit_pin();
}

function delete_digit() {
  login_state.pin = login_state.pin.slice(0, -1);
  render_login();
}

async function submit_pin() {
  login_state.busy = true;
  const reply = await request_session(login_state.store.id, login_state.pin);
  login_state.busy = false;
  if (reply.status === 200) {
    save_session(reply.body);
    return enter_with(reply.body);
  }
  if (reply.body.error === "store_locked") remember_lock(reply.body);
  Object.assign(login_state, { notice: reply.body.message, shake: true, pin: "" });
  render_login();
}

function remember_lock({ locked_until, message }) {
  login_state.locks[login_state.store.id] = { until: Date.parse(locked_until), message };
}

function enter_with(session) {
  login_state.session = session;
  show_step("welcome");
}

function show_step(step, { keep_notice = false } = {}) {
  Object.assign(login_state, { step, pin: "", shake: false });
  if (!keep_notice) login_state.notice = undefined;
  render_login();
}

async function leave() {
  end_session();
  login_state.session = undefined;
  show_step("stores");
  if (!login_state.stores.length) await load_stores();
}

start_app();
