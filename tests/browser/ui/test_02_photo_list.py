"""I-10, I-11 and I-18: the 18 products of the set, the photos every store shares, and looking a product up by its code"""
import re

from playwright.sync_api import expect

from cascade import step
from models.product import Product

BRANDS = ["Esika", "Cyzone", "Lbel", "Maquillaje", "Yanbal"]
ROWS = "[data-product-row]"
FLASH_CLASS = re.compile(r"\bflash\b")
SHEET_OPEN_CLASS = re.compile(r"\bopen\b")


@step("I-10", "I-03")
def test_i10_danubio_sees_18_products_grouped_by_brand(page, open_photo_screen):
    open_photo_screen("danubio")
    expect(page.locator(ROWS)).to_have_count(18)
    expect(page.locator("#progress-title")).to_have_text("0/18 completos")
    expect(page.locator("#store-name")).to_have_text("Danubio")
    for brand in BRANDS:
        expect(page.locator("#chips")).to_contain_text(brand)
    page.get_by_role("button", name="Cyzone", exact=True).click()
    expect(page.locator(ROWS)).to_have_count(3)
    expect(page.locator(ROWS).filter(has_text="Cyzone")).to_have_count(3)


@step("I-11", "I-03", "I-10")
def test_i11_soacha_parque_sees_the_same_photos_and_can_change_or_remove(page, api, open_photo_screen):
    danubio_token = api.login("danubio")
    api.upload_photo(danubio_token, "DF0002", "wrapped")
    open_photo_screen("soacha_parque")
    expect(page.locator(ROWS)).to_have_count(18)
    expect(page.locator('[data-replace][data-product="DF0002"][data-kind="wrapped"]')).to_be_visible()
    expect(page.locator('[data-remove][data-product="DF0002"][data-kind="wrapped"]')).to_be_visible()
    expect(page.locator('[data-pick][data-product="DF0002"][data-kind="unwrapped"]')).to_be_visible()


# One test for the whole screen rule: a code finds its product, and a code shared by two products asks which one
@step("I-18", "I-10")
def test_i18_code_finds_product_and_repeated_code_asks_which(page, services, open_photo_screen):
    services.products.save_product(Product("DF9001", "pestaninas", "Prueba", "Esika", ("200118939",), ""))
    open_photo_screen("danubio")
    page.fill("#search", "00200117467")
    page.press("#search", "Enter")
    expect(page.locator('[data-product-row="DF0008"]')).to_have_class(FLASH_CLASS)

    page.fill("#search", "200118939")
    page.press("#search", "Enter")
    expect(page.locator("#sheet h2")).to_have_text("¿Cuál producto es?")
    expect(page.locator("[data-choose-product]")).to_have_count(2)
    page.click('[data-choose-product="DF9001"]')
    expect(page.locator('[data-product-row="DF9001"]')).to_have_class(FLASH_CLASS)
    expect(page.locator("#sheet")).not_to_have_class(SHEET_OPEN_CLASS)
