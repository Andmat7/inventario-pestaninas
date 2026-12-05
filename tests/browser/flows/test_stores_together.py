"""F-01 to F-06: the five stores at the same time, each on its own phone"""
from datetime import datetime, timezone

import pytest

from browser.flows.store_pages import new_phone, open_as_store, photo_file, skip_slot, type_pin, upload_slot
from cascade import step
from daily_pins import DailyPins
from local_environment import TEST_PINS

# browser_name keeps every test of the file in the same Playwright group, so pytest does not reorder them around the data reset
pytestmark = pytest.mark.usefixtures("clean_data", "browser_name")
VALID_STORES = {"danubio": "Danubio", "soacha_parque": "Soacha Parque", "soacha_centro": "Soacha Centro", "terreros": "Terreros"}
READING_STORES = ["soacha_parque", "soacha_centro", "terreros"]


@step("F-01")
def test_f01_stores_log_in_at_once_without_mixing_sessions(browser, browser_context_args, base_url):
    phones = {store_id: new_phone(browser, browser_context_args).new_page() for store_id in [*VALID_STORES, "san_mateo"]}
    for store_id, page in phones.items():
        page.goto("/entrar.html")
        type_pin(page, store_id, TEST_PINS[store_id])
    for store_id, name in VALID_STORES.items():
        assert phones[store_id].locator(".login-title").inner_text().startswith(f"Hola {name}")
    assert "venció" in phones["san_mateo"].locator(".login-notice").inner_text()


@step("F-02", "F-01")
def test_f02_danubio_completes_the_18_products(browser, browser_context_args, api):
    page = open_as_store(browser, browser_context_args, api, "danubio", "/subir_fotos.html")
    for product_id in [f"DF{number:04d}" for number in range(1, 19)]:
        for kind in ["wrapped", "unwrapped", "open"]:
            upload_slot(page, product_id, kind)
        skip_slot(page, product_id, "barcode", "not_needed")
    assert page.locator("#progress-title").inner_text() == "18/18 completos"


@step("F-03", "F-02")
def test_f03_other_stores_see_and_edit_the_same_photos(browser, browser_context_args, api):
    phones = {store_id: open_as_store(browser, browser_context_args, api, store_id, "/subir_fotos.html") for store_id in READING_STORES}
    for page in phones.values():
        page.wait_for_selector("[data-replace]")
        assert page.locator("[data-replace]").count() == 54
        assert page.locator(".photo-slot.skipped").count() == 18
    replace_photo(phones["soacha_parque"], "DF0005", "wrapped")
    danubio = open_as_store(browser, browser_context_args, api, "danubio", "/subir_fotos.html")
    assert photo_source(danubio, "DF0005", "wrapped") == photo_source(phones["soacha_parque"], "DF0005", "wrapped")


@step("F-04", "F-03")
def test_f04_last_change_of_the_same_photo_wins(browser, browser_context_args, api):
    danubio = open_as_store(browser, browser_context_args, api, "danubio", "/subir_fotos.html")
    terreros = open_as_store(browser, browser_context_args, api, "terreros", "/subir_fotos.html")
    replace_photo(danubio, "DF0002", "wrapped")
    replace_photo(terreros, "DF0002", "wrapped")
    danubio.reload()
    assert photo_source(danubio, "DF0002", "wrapped") == photo_source(terreros, "DF0002", "wrapped")
    saved = api.call("GET", "/api/products/DF0002/photos", api.login("danubio")).json()["photos"]
    assert [photo["uploaded_by"] for photo in saved if photo["kind"] == "wrapped"] == ["terreros"]


@step("F-05", "F-01")
def test_f05_locked_store_does_not_block_the_others(api):
    for _ in range(5):
        reply = api.call("POST", "/api/sessions", json={"store_id": "soacha_centro", "pin": "0000"})
    assert reply.status_code == 423
    for store_id in ["danubio", "soacha_parque", "terreros"]:
        assert api.login(store_id)


@step("F-06", "F-01")
def test_f06_daily_pins_replace_yesterdays(browser, browser_context_args, base_url, api, services):
    pins_by_name = DailyPins(services).create(datetime.now(timezone.utc))
    page = new_phone(browser, browser_context_args).new_page()
    page.goto("/entrar.html")
    type_pin(page, "san_mateo", pins_by_name["San Mateo"])
    assert page.locator(".login-title").inner_text().startswith("Hola San Mateo")
    old_pin = api.call("POST", "/api/sessions", json={"store_id": "danubio", "pin": TEST_PINS["danubio"]})
    assert old_pin.json()["error"] in {"wrong_pin", "store_locked"}
    assert "PIN de hoy" in DailyPins.message(pins_by_name, datetime.now(timezone.utc))


def replace_photo(page, product_id: str, kind: str) -> None:
    previous = photo_source(page, product_id, kind)
    page.click(f"[data-replace][data-product='{product_id}'][data-kind='{kind}']")
    with page.expect_file_chooser() as chooser:
        page.click("[data-sheet-answer='yes']")
    chooser.value.set_files(photo_file("new.png"))
    # While uploading the slot has no saved image, so wait for a saved image that differs from the old one
    page.wait_for_function("([selector, previous]) => { const source = document.querySelector(selector)?.getAttribute('src'); return source && source !== previous; }",
                           arg=[f"[data-replace][data-product='{product_id}'][data-kind='{kind}'] img", previous])


def photo_source(page, product_id: str, kind: str) -> str:
    return page.locator(f"[data-replace][data-product='{product_id}'][data-kind='{kind}'] img").get_attribute("src")
