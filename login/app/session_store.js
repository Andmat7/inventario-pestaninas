/* The logged-in store's session (token + store), kept in localStorage until midnight; shared by every page */
const SESSION_STORAGE_KEY = "difer_session";
const LOGIN_PAGE = "entrar.html";

function save_session(session) {
  localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
}

// Answers undefined when there is no session or it already ended, so the page can send the store to log in
function read_saved_session() {
  const session = JSON.parse(localStorage.getItem(SESSION_STORAGE_KEY) || "{}");
  if (Date.parse(session.expires_at) > Date.now()) return session;
  localStorage.removeItem(SESSION_STORAGE_KEY);
}

function end_session() {
  localStorage.removeItem(SESSION_STORAGE_KEY);
}

// Pages that need a store call this first; without a session they go to the login with the reason
function require_session() {
  const session = read_saved_session();
  if (!session) location.replace(`${LOGIN_PAGE}?motivo=sesion_terminada`);
  return session;
}

function logout() {
  end_session();
  location.href = LOGIN_PAGE;
}
