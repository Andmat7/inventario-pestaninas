"""Screen fixtures: a seed before every test, the phone page, a real signed-in session, and file picks for the photo slots"""
import json
import re

import pytest

from security.token import create_token

SESSION_STORAGE_KEY = "difer_session"
# A 1x1 transparent PNG: small enough to upload, and the browser decodes it as an image
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154"
    "789c636060f8ffff3f0005fe02fea7b5a8d50000000049454e44ae426082"
)
GOOGLE_FONTS = re.compile(r"https://fonts\.(googleapis|gstatic)\.com/.*")


@pytest.fixture(autouse=True)
def fresh_seed(local_environment):
    """A photo, a PIN lock or a failed attempt left by one test would change what the next one sees"""
    local_environment.reset()


@pytest.fixture(autouse=True)
def no_external_fonts(page):
    """The test machine may have no internet; a stalled font request would hold every page load"""
    page.route(GOOGLE_FONTS, lambda route: route.abort())


@pytest.fixture
def write_session(page, base_url):
    """Stores a session the way the login screen does, on the app's own origin"""
    def write_session_json(session: dict) -> None:
        page.goto(f"{base_url}/entrar.html")
        page.evaluate("([key, value]) => localStorage.setItem(key, value)", [SESSION_STORAGE_KEY, json.dumps(session)])
    return write_session_json


@pytest.fixture
def open_photo_screen(api, write_session, base_url, page):
    """Signs the store in through the API, then opens the photo screen; answers the store's token"""
    def open_photo_screen_for(store_id: str) -> str:
        token = api.login(store_id)
        session = api.call("GET", "/api/sessions/current", token).json()
        write_session({"token": token, **session})
        page.goto(f"{base_url}/subir_fotos.html")
        page.locator(".upload-row").first.wait_for()
        return token
    return open_photo_screen_for


@pytest.fixture
def log_in_on_screen(page, base_url):
    """Goes through the login screen: store, then the four PIN digits on the keypad"""
    def log_in_on_screen_with(store_id: str, pin: str) -> None:
        page.goto(f"{base_url}/entrar.html")
        page.click(f'[data-store="{store_id}"]')
        type_digits(page, pin)
        # The PIN step shows the same greeting, so wait for the welcome links that only exist once the session is saved
        page.get_by_role("link", name="Subir fotos").wait_for()
    return log_in_on_screen_with


@pytest.fixture
def type_pin(page):
    """Taps the digits on the on-screen keypad, one at a time"""
    return lambda digits: type_digits(page, digits)


@pytest.fixture
def pick_file(page):
    """Taps a button that leads to the file chooser and answers it with the given file;
    an empty slot ([data-pick]) first opens its options sheet, so «Tomar o elegir foto» is tapped there"""
    def pick_file_for_slot(selector: str, file: dict) -> None:
        with page.expect_file_chooser() as chooser_info:
            page.click(selector)
            if "[data-pick]" in selector:
                page.click("#sheet [data-take-photo]")
        chooser_info.value.set_files(file)
    return pick_file_for_slot


@pytest.fixture
def png_file() -> dict:
    return {"name": "foto.png", "mimeType": "image/png", "buffer": PNG_BYTES}


@pytest.fixture
def expired_session(services, base_url, page, write_session):
    """Local expiry still in the future but the token is already past: only the server can say the session ended"""
    def expired_session_for_store(store_id: str, store_name: str) -> None:
        past = "2000-01-01T00:00:00Z"
        claims = {"store_id": store_id, "photo_set_ids": ["pestaninas"], "expires_at": past}
        token = create_token(claims, services.settings.token_secret)
        write_session({"token": token, "expires_at": "2099-01-01T00:00:00Z", "store": {"id": store_id, "name": store_name}, "photo_set_ids": ["pestaninas"]})
    return expired_session_for_store


def type_digits(page, digits: str) -> None:
    for digit in digits:
        page.click(f'[data-digit="{digit}"]')
