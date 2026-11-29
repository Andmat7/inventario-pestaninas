"""Login with the store's daily PIN, and the current session"""
from errors import PinExpired, StoreLocked, WrongPin
from handlers.auth import require_session
from handlers.http import Request, iso_utc
from models.store_pin import COLOMBIA, StorePin
from security.pin import validate_pin_format, verify_pin
from security.token import create_token
from storage.services import Services


def create_session(request: Request, services: Services) -> tuple[int, dict]:
    pin = validate_pin_format(request.body.get("pin"))
    store = services.stores.get_store(request.text("store_id"))
    store_pin, now = services.stores.get_pin(store.id), services.now()
    if store_pin.is_locked(now):
        raise _locked_error(store_pin)
    if store_pin.is_expired(now):
        raise PinExpired()
    if not verify_pin(pin, store_pin.pin_hash):
        _reject_pin(store_pin, services)
    services.stores.update_attempts(store_pin.with_success())
    claims = {"store_id": store.id, "photo_set_ids": _set_ids(services), "expires_at": iso_utc(store_pin.expires_at)}
    token = create_token(claims, services.settings.token_secret)
    return 200, {"token": token, **_session_json(claims, services)}


def show_current_session(request: Request, services: Services) -> tuple[int, dict]:
    claims = require_session(request, services)
    return 200, _session_json(claims, services)


def _reject_pin(store_pin: StorePin, services: Services) -> None:
    failed_pin = store_pin.with_failure(services.now())
    services.stores.update_attempts(failed_pin)
    if failed_pin.is_locked(services.now()):
        raise _locked_error(failed_pin)
    attempts_text = "Te queda 1 intento" if failed_pin.attempts_left == 1 else f"Te quedan {failed_pin.attempts_left} intentos"
    raise WrongPin(f"PIN incorrecto. {attempts_text}", attempts_left=failed_pin.attempts_left)


def _locked_error(store_pin: StorePin) -> StoreLocked:
    local_time = store_pin.locked_until.astimezone(COLOMBIA).strftime("%H:%M")
    return StoreLocked(f"Demasiados intentos. Intenta de nuevo a las {local_time}", locked_until=iso_utc(store_pin.locked_until))


# Every store may upload photos of every set for now
def _set_ids(services: Services) -> list[str]:
    return [product_set.id for product_set in services.products.list_product_sets()]


def _session_json(claims: dict, services: Services) -> dict:
    store = services.stores.get_store(claims["store_id"])
    return {"expires_at": claims["expires_at"], "store": store.to_json(), "photo_set_ids": claims["photo_set_ids"]}
