/* Sends today's count to the API a moment after each change; without signal it waits on the phone and tries again */
const SYNC_DELAY_MS = 1500;
const SYNC_RETRY_MS = 30_000;
const SYNC_TEXTS = { saved: "☁️ Guardado en el servidor", saving: "Guardando…", offline: "📴 Sin señal · se guarda al volver" };

let sync_timer;

async function start_count_sync() {
  document.addEventListener("countchange", () => schedule_sync(SYNC_DELAY_MS));
  window.addEventListener("online", () => schedule_sync(0));
  await restore_server_count();
  show_sync_status(has_unsynced_changes() ? "saving" : "saved");
  if (has_unsynced_changes()) schedule_sync(0);
}

// A phone with nothing counted today first takes the server's count, so it never overwrites what another phone sent
async function restore_server_count() {
  if (daily_count.updatedAt) return;
  try {
    const count = await api_request("GET", `/api/counts/${read_saved_session().store.id}/${SET_ID}/${today_iso()}`);
    count.items.forEach(restore_item);
    save_daily_count();
    localStorage.setItem(synced_key(), String(daily_count.updatedAt));
    render();
  } catch (error) {
    if (!(error instanceof ApiFailure && error.status === 404) && !is_offline_error(error)) show_toast(error.message);
  }
}

function restore_item({ product_id, labeled, unlabeled }) {
  daily_count.counts[product_id] = labeled;
  if (unlabeled) daily_count.unlabeled[product_id] = unlabeled;
}

// The last change already accepted by the server, so a reload knows whether something is still pending
const synced_key = () => `${daily_count_key()}_synced`;
const has_unsynced_changes = () => (daily_count.updatedAt ?? 0) > Number(localStorage.getItem(synced_key()) || 0);

function schedule_sync(delay) {
  clearTimeout(sync_timer);
  sync_timer = setTimeout(sync_count, delay);
}

async function sync_count() {
  if (!has_unsynced_changes()) return show_sync_status("saved");
  const updated_at = daily_count.updatedAt;
  show_sync_status("saving");
  try {
    await api_request("POST", "/api/counts", count_payload());
    localStorage.setItem(synced_key(), String(updated_at));
    if (has_unsynced_changes()) return schedule_sync(0);
    show_sync_status("saved");
  } catch (error) {
    show_sync_status(is_offline_error(error) ? "offline" : "error", error.message);
    schedule_sync(SYNC_RETRY_MS);
  }
}

// Only products of the catalog are sent, so a count saved by an older version of the page can never be rejected forever
function count_payload() {
  const counted_codes = PRODUCTS.map((product) => product.code).filter(is_product_counted);
  const items = counted_codes.map((code) => ({ product_id: code, labeled: mode_count(code, "labeled") ?? 0, unlabeled: mode_count(code, "unlabeled") ?? 0 }));
  return { set_id: SET_ID, date: today_iso(), counted_at: new Date().toISOString(), items };
}

function show_sync_status(status, message = "") {
  const element = select("#sync-status");
  element.textContent = SYNC_TEXTS[status] ?? `⚠️ ${message}`;
  element.dataset.status = status;
}
