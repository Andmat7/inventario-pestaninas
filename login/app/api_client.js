/* Calls to /api with the session token; failures arrive as ApiFailure with the server's JSON (tests/README.md, error table) */
const SESSION_ERRORS = ["missing_token", "invalid_token", "session_expired"];

class ApiFailure extends Error {
  constructor(status, body) {
    super(body.message || "Algo salió mal");
    this.status = status;
    this.body = body;
  }
}

// A dropped connection rejects with a TypeError from fetch, so callers can tell "no signal" from "the server said no"
async function api_request(method, path, body) {
  const headers = { "content-type": "application/json" };
  const session = read_saved_session();
  if (session) headers.authorization = `Bearer ${session.token}`;
  const response = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const reply = response.status === 204 ? {} : await response.json();
  if (response.ok) return reply;
  if (session && SESSION_ERRORS.includes(reply.error)) send_to_login();
  throw new ApiFailure(response.status, reply);
}

function send_to_login() {
  end_session();
  location.replace(`${LOGIN_PAGE}?motivo=sesion_terminada`);
}

const is_offline_error = (error) => error instanceof TypeError;
