"""C-00 to C-07: the daily count saved on the phone first and then on the server"""
from urllib.parse import unquote

import jsonschema
import pytest

from backend.api.response_schemas import SCHEMAS
from browser.flows.store_pages import open_as_store
from cascade import step

# browser_name keeps every test of the file in the same Playwright group, so pytest does not reorder them around the data reset
pytestmark = pytest.mark.usefixtures("clean_data", "browser_name")
SAVED_TEXT = "Guardado en el servidor"


def tap_plus(page, product_id: str, mode: str = "labeled", times: int = 1) -> None:
    for _ in range(times):
        page.click(f"[data-step='1'][data-code='{product_id}'][data-mode='{mode}']")


def today(page) -> str:
    return page.evaluate("today_iso()")


@step("C-00")
def test_c00_every_store_counts_the_same_set(browser, browser_context_args, api):
    for store_id in ["danubio", "soacha_parque", "soacha_centro", "terreros"]:
        page = open_as_store(browser, browser_context_args, api, store_id, "/inventario_pestaninas_v6.html")
        page.wait_for_selector(".quick-row")
        assert page.locator(".quick-row").count() == 18
        page.context.close()


@step("C-01", "C-00")
def test_c01_without_signal_the_count_stays_on_the_phone(browser, browser_context_args, api):
    page = open_as_store(browser, browser_context_args, api, "danubio", "/inventario_pestaninas_v6.html")
    page.wait_for_selector(".quick-row")
    page.context.set_offline(True)
    tap_plus(page, "DF0002", times=3)
    tap_plus(page, "DF0002", "unlabeled")
    page.wait_for_selector("#sync-status[data-status='offline']", timeout=10_000)
    saved = page.evaluate("JSON.parse(localStorage.getItem(daily_count_key()))")
    assert saved["counts"]["DF0002"] == 3 and saved["unlabeled"]["DF0002"] == 1
    page.context.set_offline(False)
    page.evaluate("window.dispatchEvent(new Event('online'))")
    page.wait_for_selector(f"#sync-status:has-text('{SAVED_TEXT}')", timeout=10_000)


@step("C-02", "C-01")
def test_c02_server_has_the_synced_count(api):
    token = api.login("danubio")
    count = latest_count(api, token, "danubio")
    item = next(item for item in count["items"] if item["product_id"] == "DF0002")
    assert (item["labeled"], item["unlabeled"]) == (3, 1)


@step("C-03", "C-02")
def test_c03_sending_again_replaces_instead_of_adding(browser, browser_context_args, api):
    page = open_as_store(browser, browser_context_args, api, "danubio", "/inventario_pestaninas_v6.html")
    page.wait_for_selector(".quick-row")
    tap_plus(page, "DF0002")
    page.wait_for_selector(f"#sync-status:has-text('{SAVED_TEXT}')", timeout=10_000)
    page.wait_for_timeout(2500)
    item = next(item for item in latest_count(api, api.login("danubio"), "danubio")["items"] if item["product_id"] == "DF0002")
    assert (item["labeled"], item["unlabeled"]) == (4, 1)


@step("C-04", "C-02")
def test_c04_count_answer_matches_its_schema(api):
    jsonschema.validate(latest_count(api, api.login("danubio"), "danubio"), SCHEMAS["J-31"])


@step("C-05", "C-04")
def test_c05_expected_stock_is_zero_so_difference_equals_units(api):
    for item in latest_count(api, api.login("danubio"), "danubio")["items"]:
        assert item["expected"] == 0
        assert item["difference"] == item["labeled"] + item["unlabeled"]


@step("C-06", "C-00")
def test_c06_whatsapp_report_works_even_if_the_server_is_down(browser, browser_context_args, api):
    page = open_as_store(browser, browser_context_args, api, "terreros", "/inventario_pestaninas_v6.html")
    page.wait_for_selector(".quick-row")
    page.route("**/api/**", lambda route: route.abort())
    # WhatsApp itself is never contacted: the test only reads the address the page opens
    page.context.route("https://api.whatsapp.com/**", lambda route: route.fulfill(body="whatsapp"))
    tap_plus(page, "DF0003", times=2)
    page.click("#send")
    with page.expect_popup() as popup:
        page.click("#send-whatsapp")
    report = unquote(popup.value.url.split("text=", 1)[1])
    assert report.startswith("📋 *Conteo pestañinas*")
    assert "Terreros" in report and "DF0003 Mascara De Pestañas Max Volume Lash: 2" in report


@step("C-07", "C-02")
def test_c07_a_store_cannot_read_another_stores_count(api):
    reply = api.call("GET", f"/api/counts/danubio/pestaninas/{latest_date(api)}", api.login("terreros"))
    assert reply.status_code == 403
    jsonschema.validate(reply.json(), SCHEMAS["J-16"])


def latest_count(api, token: str, store_id: str) -> dict:
    reply = api.call("GET", f"/api/counts/{store_id}/pestaninas/{latest_date(api)}", token)
    assert reply.status_code == 200, reply.text
    return reply.json()


def latest_date(api) -> str:
    """The phone's date (Colombia): the browser context runs in America/Bogota"""
    from datetime import datetime, timedelta, timezone

    return datetime.now(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d")
