"""I-12 to I-17: taking, refusing, retrying, replacing, removing and filtering photos on the phone"""
import re

from playwright.sync_api import expect

from cascade import step

ROWS = "[data-product-row]"
PROGRESS = "#progress-title"
TOAST = "#toast"
FLASH_CLASS = re.compile(r"\bflash\b")
DONE_CLASS = re.compile(r"\bdone\b")
SHEET_OPEN_CLASS = re.compile(r"\bopen\b")
SAVED_TOAST = "Foto guardada ✓"
DF0002_BOX_PICK = '[data-pick][data-product="DF0002"][data-kind="wrapped"]'
DF0002_BOX_FILLED = '[data-replace][data-product="DF0002"][data-kind="wrapped"]'
DF0002_BOX_REMOVE = '[data-remove][data-product="DF0002"][data-kind="wrapped"]'
OTHER_DF0002_PICKS = [f'[data-pick][data-product="DF0002"][data-kind="{kind}"]' for kind in ["unwrapped", "open", "barcode"]]
DF0002_BOX_RETRY = '[data-retry][data-product="DF0002"][data-kind="wrapped"]'
SIGNAL_LOST = re.compile(r".*/s3/.*")


@step("I-12", "I-10")
def test_i12_wrapped_photo_is_saved_and_counter_advances_with_all_four(page, open_photo_screen, pick_file, png_file):
    open_photo_screen("danubio")
    pick_file(DF0002_BOX_PICK, png_file)
    expect(page.locator(TOAST)).to_have_text(SAVED_TOAST)
    expect(page.locator(DF0002_BOX_FILLED)).to_be_visible()
    expect(page.locator(PROGRESS)).to_have_text("0/18 completos")

    for slot_pick in OTHER_DF0002_PICKS:
        pick_file(slot_pick, png_file)
        expect(page.locator(slot_pick)).to_have_count(0)
    expect(page.locator(PROGRESS)).to_have_text("1/18 completos")


@step("I-13", "I-12")
def test_i13_pdf_is_refused_with_message(page, open_photo_screen, pick_file):
    open_photo_screen("danubio")
    pdf_file = {"name": "ficha.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4\n%test\n"}
    pick_file(DF0002_BOX_PICK, pdf_file)
    expect(page.locator(TOAST)).to_have_text("El archivo no es una imagen")
    expect(page.locator(DF0002_BOX_PICK)).to_be_visible()


@step("I-14", "I-12")
def test_i14_lost_signal_keeps_the_photo_and_retry_saves_it(page, open_photo_screen, pick_file, png_file):
    open_photo_screen("danubio")
    page.route(SIGNAL_LOST, lambda route: route.abort())
    pick_file(DF0002_BOX_PICK, png_file)
    expect(page.locator(TOAST)).to_have_text("Se cortó la señal. Toca la foto para reintentar")
    failed_slot = page.locator(".photo-slot.failed")
    expect(failed_slot).to_have_count(1)
    expect(failed_slot.locator("img")).to_be_visible()

    page.unroute(SIGNAL_LOST)
    page.click(DF0002_BOX_RETRY)
    expect(page.locator(TOAST)).to_have_text(SAVED_TOAST)
    expect(page.locator(DF0002_BOX_FILLED)).to_be_visible()
    expect(page.locator(".photo-slot.failed")).to_have_count(0)


# The replace sheet is the app's own, so the browser's confirm() dialog must never appear
@step("I-15", "I-12")
def test_i15_replace_asks_in_app_sheet_and_no_keeps_the_photo(page, api, open_photo_screen, pick_file, png_file):
    api.upload_photo(api.login("danubio"), "DF0002", "wrapped")
    browser_dialogs = []
    page.on("dialog", lambda dialog: (browser_dialogs.append(dialog.message), dialog.dismiss()))
    open_photo_screen("danubio")
    page.evaluate("document.querySelector('#photo-picker').addEventListener('click', () => { window.picker_opened = true; })")

    page.click(DF0002_BOX_FILLED)
    expect(page.locator("#sheet")).to_have_class(SHEET_OPEN_CLASS)
    expect(page.locator("#sheet h2")).to_have_text("¿Cambiar la foto «Con envoltorio»?")
    page.click('[data-sheet-answer="no"]')
    expect(page.locator("#sheet")).not_to_have_class(SHEET_OPEN_CLASS)
    assert page.evaluate("window.picker_opened === true") is False
    expect(page.locator(DF0002_BOX_FILLED)).to_be_visible()

    page.click(DF0002_BOX_FILLED)
    pick_file('[data-sheet-answer="yes"]', png_file)
    expect(page.locator(TOAST)).to_have_text(SAVED_TOAST)
    assert browser_dialogs == []


@step("I-16", "I-12")
def test_i16_remove_deletes_the_photo_and_the_slot_goes_back_to_empty(page, api, open_photo_screen):
    token = api.login("danubio")
    api.upload_photo(token, "DF0002", "wrapped")
    open_photo_screen("danubio")
    page.click(DF0002_BOX_REMOVE)
    expect(page.locator(TOAST)).to_have_text("Foto quitada")
    expect(page.locator(DF0002_BOX_PICK)).to_be_visible()
    expect(page.locator('[data-product-row="DF0002"]')).not_to_have_class(DONE_CLASS)
    expect(page.locator(PROGRESS)).to_have_text("0/18 completos")
    assert api.call("GET", "/api/products/DF0002/photos", token).json()["photos"] == []


@step("I-17", "I-12")
def test_i17_missing_filter_shows_only_incomplete_products(page, api, open_photo_screen):
    token = api.login("danubio")
    for kind in ["wrapped", "unwrapped", "open", "barcode"]:
        api.upload_photo(token, "DF0001", kind)
    open_photo_screen("danubio")
    expect(page.locator(PROGRESS)).to_have_text("1/18 completos")

    page.click('[data-filter="__missing"]')
    expect(page.locator(ROWS)).to_have_count(17)
    expect(page.locator('[data-product-row="DF0001"]')).to_have_count(0)
    expect(page.locator('[data-filter="__missing"]')).to_contain_text("Faltan fotos (17)")
