/* Login against the real API; mock_sessions.js answers the same calls without a server (entrar_mockup.html) */
const LOGIN_HINT_HTML = "";

async function fetch_stores() {
  return (await api_request("GET", "/api/stores")).stores;
}

// Answers { status, body } like the mock, so the screen handles both the same way
async function request_session(store_id, pin) {
  try {
    return { status: 200, body: await api_request("POST", "/api/sessions", { store_id, pin }) };
  } catch (error) {
    if (error instanceof ApiFailure) return { status: error.status, body: error.body };
    return { status: 0, body: { error: "offline", message: "Sin conexión. Revisa la señal e intenta de nuevo" } };
  }
}
