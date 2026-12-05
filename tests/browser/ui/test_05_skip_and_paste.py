"""I-20 and I-21: closing a slot without photo, and photos that arrive dragged from another window or pasted"""
import base64
import re

from playwright.sync_api import expect

from cascade import step

PROGRESS = "#progress-title"
TOAST = "#toast"
DF0002_BARCODE = '[data-product="DF0002"][data-kind="barcode"]'

# Builds a DataTransfer like the one the browser hands over, then fires the event the way a real paste or drop does
FIRE_TRANSFER = """([selector, event_name, png_base64, html]) => {
    const transfer = new DataTransfer();
    if (png_base64) {
        const bytes = Uint8Array.from(atob(png_base64), (character) => character.charCodeAt(0));
        transfer.items.add(new File([bytes], "copiada.png", { type: "image/png" }));
    }
    if (html) transfer.setData("text/html", html);
    if (!png_base64 && !html) transfer.setData("text/plain", "DF0002");
    const target = document.querySelector(selector);
    target.focus();
    const options = { bubbles: true, cancelable: true };
    const event = event_name === "paste" ? new ClipboardEvent("paste", { ...options, clipboardData: transfer }) : new DragEvent("drop", { ...options, dataTransfer: transfer });
    return target.dispatchEvent(event);
}"""


@step("I-20", "I-12")
def test_i20_not_needed_closes_the_slot_and_the_cross_opens_it_again(page, api, open_photo_screen):
    token = api.login("danubio")
    for kind in ["wrapped", "unwrapped", "open"]:
        api.upload_photo(token, "DF0002", kind)
    open_photo_screen("danubio")
    page.click(f"[data-pick]{DF0002_BARCODE}")
    expect(page.locator("#sheet h2")).to_have_text("Foto «Código de barras»")
    page.click(f'[data-skip-reason="not_needed"]{DF0002_BARCODE}')
    expect(page.locator(f".photo-slot.skipped{DF0002_BARCODE}")).to_contain_text("No es necesario")
    expect(page.locator(PROGRESS)).to_have_text("1/18 completos")

    page.reload()
    expect(page.locator(f".photo-slot.skipped{DF0002_BARCODE}")).to_be_visible()
    page.click(f"[data-remove]{DF0002_BARCODE}")
    expect(page.locator(TOAST)).to_have_text("Casilla abierta otra vez")
    expect(page.locator(f"[data-pick]{DF0002_BARCODE}")).to_be_visible()
    expect(page.locator(PROGRESS)).to_have_text("0/18 completos")


@step("I-21", "I-12")
def test_i21_pasted_and_dropped_photos_upload_and_text_stays_text(page, api, open_photo_screen, png_file):
    saved = api.upload_photo(api.login("danubio"), "DF0003", "wrapped")
    open_photo_screen("danubio")
    png_base64 = base64.b64encode(png_file["buffer"]).decode()

    page.evaluate(FIRE_TRANSFER, ['[data-pick][data-product="DF0002"][data-kind="open"]', "paste", png_base64, ""])
    expect(page.locator('[data-replace][data-product="DF0002"][data-kind="open"]')).to_be_visible()

    # Dropped on the row, not on a slot: it goes to the first slot still open
    page.evaluate(FIRE_TRANSFER, ['[data-product-row="DF0002"] .row-text', "drop", png_base64, ""])
    expect(page.locator('[data-replace][data-product="DF0002"][data-kind="wrapped"]')).to_be_visible()

    # Another browser may hand over only the image's address: the page downloads it
    page.evaluate(FIRE_TRANSFER, [f"[data-pick]{DF0002_BARCODE}", "drop", "", f'<img src="{saved["url"]}">'])
    expect(page.locator(f"[data-replace]{DF0002_BARCODE}")).to_be_visible()

    # From the options sheet of the «+»: its zone takes the paste, and the sheet closes once the photo is on its way
    page.click('[data-pick][data-product="DF0004"][data-kind="wrapped"]')
    page.evaluate(FIRE_TRANSFER, ["#sheet .paste-zone", "paste", png_base64, ""])
    expect(page.locator('[data-replace][data-product="DF0004"][data-kind="wrapped"]')).to_be_visible()
    expect(page.locator("#sheet")).not_to_have_class(re.compile(r"open"))

    assert page.evaluate(FIRE_TRANSFER, ["#search", "paste", "", ""]) is True
