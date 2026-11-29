/* Stand-in for the sessions API (entrar_mockup.html): same calls and the same JSON as session_api.js,
   so the screen can be reviewed without a server */
const MOCK_STORES = [
  { id: "danubio", name: "Danubio" },
  { id: "san_mateo", name: "San Mateo" },
  { id: "soacha_centro", name: "Soacha Centro" },
  { id: "soacha_parque", name: "Soacha Parque" },
  { id: "terreros", name: "Terreros" },
];

// Test PINs from the local seed; San Mateo still has yesterday's PIN so the expired message can be seen
const TEST_PINS = { danubio: "4821", soacha_parque: "3917", soacha_centro: "6054", terreros: "7289", san_mateo: "5136" };
const EXPIRED_PIN_STORE_IDS = ["san_mateo"];
const MAX_PIN_ATTEMPTS = 5;
const LOCK_MINUTES = 15;

const pin_attempts = {};

const LOGIN_HINT_HTML = /* html */ `
  <details class="test-pins"><summary>${ICONS.sparkle}Mockup · PINs de prueba</summary>
    <ul>${MOCK_STORES.map((store) => `<li>${store.name}<b>${EXPIRED_PIN_STORE_IDS.includes(store.id) ? "vencido" : TEST_PINS[store.id]}</b></li>`).join("")}</ul>
    <p>Un PIN equivocado 5 veces bloquea la tienda ${LOCK_MINUTES} minutos.</p></details>`;

async function fetch_stores() {
  return MOCK_STORES;
}

async function request_session(store_id, pin) {
  if (!/^\d{4}$/.test(pin)) return error_reply(400, "invalid_pin_format", "El PIN son 4 números");
  const store = MOCK_STORES.find((candidate) => candidate.id === store_id);
  if (!store) return error_reply(404, "store_not_found", "Esa tienda no existe");
  const attempts = (pin_attempts[store_id] ??= { failed: 0, locked_until: 0 });
  if (attempts.locked_until > Date.now()) return locked_reply(attempts);
  if (EXPIRED_PIN_STORE_IDS.includes(store_id)) return error_reply(401, "pin_expired", "Ese PIN ya venció. Pide el de hoy al administrador");
  if (TEST_PINS[store_id] !== pin) return register_wrong_pin(attempts);
  attempts.failed = 0;
  return { status: 200, body: session_body(store) };
}

function register_wrong_pin(attempts) {
  attempts.failed += 1;
  const attempts_left = MAX_PIN_ATTEMPTS - attempts.failed;
  if (attempts_left > 0) return error_reply(401, "wrong_pin", `PIN incorrecto. ${attempts_left === 1 ? "Te queda 1 intento" : `Te quedan ${attempts_left} intentos`}`, { attempts_left });
  attempts.failed = 0;
  attempts.locked_until = Date.now() + LOCK_MINUTES * 60_000;
  return locked_reply(attempts);
}

function locked_reply(attempts) {
  const locked_until = new Date(attempts.locked_until);
  const time = locked_until.toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit", hour12: false });
  return error_reply(423, "store_locked", `Demasiados intentos. Intenta de nuevo a las ${time}`, { locked_until: locked_until.toISOString() });
}

// The PIN lasts one day, so the session ends at midnight instead of a fixed number of hours
function session_body(store) {
  const midnight = new Date();
  midnight.setHours(24, 0, 0, 0);
  return { token: `mock.${store.id}.${Date.now()}`, expires_at: midnight.toISOString(), store, photo_set_ids: ["pestaninas"] };
}

const error_reply = (status, error, message, extra = {}) => ({ status, body: { error, message, ...extra } });
