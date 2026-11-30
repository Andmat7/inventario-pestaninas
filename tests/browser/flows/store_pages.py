"""Opens the pages as a given store, each in its own browser context (its own localStorage), like separate phones"""
import json
import struct
import zlib


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


# A 1×1 pink PNG built here, so the upload goes through the real path without image files in the repo
TINY_PNG = (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + _png_chunk(b"IDAT", zlib.compress(b"\x00\xd6\x43\x8f")) + _png_chunk(b"IEND", b""))


def photo_file(name: str = "photo.png") -> dict:
    return {"name": name, "mimeType": "image/png", "buffer": TINY_PNG}


def new_phone(browser, browser_context_args: dict):
    """New browser context (its own localStorage) that can only reach the local server: tests never depend on internet"""
    context = browser.new_context(**browser_context_args)
    local_origin = browser_context_args["base_url"]
    context.route(lambda url: not url.startswith(local_origin), lambda route: route.abort())
    return context


def open_as_store(browser, browser_context_args: dict, api, store_id: str, path: str):
    """New phone already logged in as the store, showing the page at path"""
    reply = api.call("POST", "/api/sessions", json={"store_id": store_id, "pin": _test_pin(store_id)})
    reply.raise_for_status()
    context = new_phone(browser, browser_context_args)
    context.add_init_script(f"localStorage.setItem('difer_session', {json.dumps(json.dumps(reply.json()))})")
    page = context.new_page()
    page.goto(path)
    return page


def type_pin(page, store_id: str, pin: str) -> None:
    page.click(f"[data-store='{store_id}']")
    for digit in pin:
        page.click(f"[data-digit='{digit}']")


def upload_slot(page, product_id: str, kind: str, name: str = "photo.png") -> None:
    """Taps an empty slot, then «Tomar o elegir foto», picks the file and waits until the photo is saved"""
    with page.expect_file_chooser() as chooser:
        page.click(f"[data-pick][data-product='{product_id}'][data-kind='{kind}']")
        page.click("#sheet [data-take-photo]")
    chooser.value.set_files(photo_file(name))
    page.wait_for_selector(f"[data-replace][data-product='{product_id}'][data-kind='{kind}']")


def skip_slot(page, product_id: str, kind: str, reason: str) -> None:
    """Taps an empty slot, picks the reason in its options sheet and waits until the slot shows it"""
    target = f"[data-product='{product_id}'][data-kind='{kind}']"
    page.click(f"[data-pick]{target}")
    page.click(f"[data-skip-reason='{reason}']{target}")
    page.wait_for_selector(f".photo-slot.skipped{target}")


def _test_pin(store_id: str) -> str:
    from local_environment import TEST_PINS

    return TEST_PINS[store_id]
