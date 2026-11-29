"""I-01 to I-09: login screen, PIN keypad, lockout, expired PIN, and the session that lasts until midnight"""
import re

from playwright.sync_api import expect

from cascade import step
from local_environment import TEST_PINS

WRONG_PIN = "1357"
LOCK_ICON_PATH = 'path[d^="M8 11V7"]'


@step("I-01")
def test_i01_entrance_lists_the_five_stores(page, base_url):
    page.goto(f"{base_url}/entrar.html")
    expect(page.locator("[data-store]")).to_have_count(len(TEST_PINS))
    store_ids = page.locator("[data-store]").evaluate_all("buttons => buttons.map(button => button.dataset.store)")
    assert set(store_ids) == set(TEST_PINS)


@step("I-02", "I-01")
def test_i02_store_opens_pin_boxes_and_keypad_and_keyboard_works(page, base_url):
    page.goto(f"{base_url}/entrar.html")
    page.click('[data-store="danubio"]')
    expect(page.locator(".pin-boxes i")).to_have_count(4)
    expect(page.locator(".keypad .key")).to_have_count(11)
    page.keyboard.press("4")
    expect(page.locator(".pin-boxes i.filled")).to_have_count(1)
    page.keyboard.press("Backspace")
    expect(page.locator(".pin-boxes i.filled")).to_have_count(0)


@step("I-03", "I-02")
def test_i03_right_pin_enters_only_after_four_digits(page, base_url, type_pin):
    page.goto(f"{base_url}/entrar.html")
    page.click('[data-store="danubio"]')
    type_pin(TEST_PINS["danubio"][:3])
    expect(page.locator(".pin-boxes i.filled")).to_have_count(3)
    expect(page.get_by_role("link", name="Subir fotos")).to_have_count(0)
    type_pin(TEST_PINS["danubio"][3])
    expect(page.locator(".login-title")).to_have_text("Hola Danubio 👋")
    expect(page.locator("a.store-button b")).to_have_text(["Contar pestañinas", "Subir fotos"])


@step("I-04", "I-02")
def test_i04_wrong_pin_shakes_clears_and_counts_attempts(page, base_url, type_pin):
    page.goto(f"{base_url}/entrar.html")
    page.click('[data-store="terreros"]')
    expected_notices = [
        "PIN incorrecto. Te quedan 4 intentos",
        "PIN incorrecto. Te quedan 3 intentos",
        "PIN incorrecto. Te quedan 2 intentos",
        "PIN incorrecto. Te queda 1 intento",
    ]
    for notice in expected_notices:
        type_pin(WRONG_PIN)
        expect(page.locator(".login-notice")).to_have_text(notice)
        expect(page.locator(".pin-boxes i.filled")).to_have_count(0)
    expect(page.locator(".pin-boxes")).to_have_class(re.compile(r"\bshake\b"))


# soacha_centro is only used here, so the lock does not reach the other screen tests
@step("I-05", "I-04")
def test_i05_locked_store_shows_time_disables_keypad_and_shows_lock(page, base_url, type_pin):
    page.goto(f"{base_url}/entrar.html")
    page.click('[data-store="soacha_centro"]')
    for _ in range(5):
        type_pin(WRONG_PIN)
        expect(page.locator(".pin-boxes i.filled")).to_have_count(0)
    expect(page.locator(".login-notice")).to_have_text(re.compile(r"Demasiados intentos\. Intenta de nuevo a las \d{2}:\d{2}"))
    expect(page.locator(".keypad")).to_have_class(re.compile(r"\bdisabled\b"))
    page.keyboard.press("6")
    expect(page.locator(".pin-boxes i.filled")).to_have_count(0)
    page.click(".compare-button")
    expect(page.locator('[data-store="soacha_centro"] ' + LOCK_ICON_PATH)).to_have_count(1)
    expect(page.locator('[data-store="danubio"] ' + LOCK_ICON_PATH)).to_have_count(0)


@step("I-06", "I-02")
def test_i06_expired_pin_asks_for_todays_pin(page, base_url, type_pin):
    page.goto(f"{base_url}/entrar.html")
    page.click('[data-store="san_mateo"]')
    type_pin(TEST_PINS["san_mateo"])
    expect(page.locator(".login-notice")).to_have_text("Ese PIN ya venció. Pide el de hoy al administrador")


@step("I-07", "I-03")
def test_i07_reload_keeps_the_session_in_local_storage(page, base_url, log_in_on_screen):
    log_in_on_screen("danubio", TEST_PINS["danubio"])
    page.reload()
    expect(page.locator(".login-title")).to_have_text("Hola Danubio 👋")
    token = page.evaluate("JSON.parse(localStorage.getItem('difer_session')).token")
    assert token


# Two ways the session can end: the saved expiry has passed, or the server rejects a token that still looks fresh
@step("I-08", "I-07")
def test_i08_ended_session_sends_store_back_with_notice(page, base_url, expired_session):
    notice = "Tu sesión terminó. Inicia sesión de nuevo"
    expired_session("danubio", "Danubio")
    page.goto(f"{base_url}/subir_fotos.html")
    expect(page).to_have_url(re.compile(r"entrar\.html\?motivo=sesion_terminada"))
    expect(page.locator(".login-notice")).to_have_text(notice)
    assert page.evaluate("localStorage.getItem('difer_session')") is None

    page.goto(f"{base_url}/entrar.html")
    page.evaluate("() => localStorage.clear()")
    expired_session("danubio", "Danubio")
    page.goto(f"{base_url}/subir_fotos.html")
    expect(page).to_have_url(re.compile(r"entrar\.html\?motivo=sesion_terminada"))
    expect(page.locator(".login-notice")).to_have_text(notice)


@step("I-09", "I-03")
def test_i09_logout_clears_the_token_and_returns_to_stores(page, base_url, log_in_on_screen):
    log_in_on_screen("danubio", TEST_PINS["danubio"])
    page.get_by_role("button", name="Salir").click()
    expect(page.locator("[data-store]")).to_have_count(len(TEST_PINS))
    assert page.evaluate("localStorage.getItem('difer_session')") is None
