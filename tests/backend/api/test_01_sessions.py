"""A-01 to A-11: health, stores, login, the current session and the tokens"""
from datetime import datetime, timedelta, timezone

import pytest

from backend.api.answers import assert_answer
from cascade import step
from local_environment import TEST_PINS
from security.token import create_token

pytestmark = pytest.mark.usefixtures("clean_data")
WRONG_PIN = "1357"


@step("A-01")
def test_a01_health(api):
    assert_answer(api.call("GET", "/api/health"), 200, "J-01")


@step("A-02")
def test_a02_stores_without_token(api):
    body = assert_answer(api.call("GET", "/api/stores"), 200, "J-02")
    assert {store["id"] for store in body["stores"]} == set(TEST_PINS)


@step("A-03")
def test_a03_login_with_right_pin(api):
    reply = api.call("POST", "/api/sessions", json={"store_id": "danubio", "pin": TEST_PINS["danubio"]})
    assert assert_answer(reply, 200, "J-03")["store"]["id"] == "danubio"


@step("A-04", "A-03")
def test_a04_wrong_pin_answers_attempts_left(api):
    reply = api.call("POST", "/api/sessions", json={"store_id": "danubio", "pin": WRONG_PIN})
    assert assert_answer(reply, 401, "J-04")["attempts_left"] == 4


# soacha_centro is locked on purpose, so the other tests of this file keep their stores
@step("A-05", "A-04")
def test_a05_five_wrong_pins_lock_the_store(api):
    for _ in range(4):
        assert_answer(_login(api, "soacha_centro", WRONG_PIN), 401, "J-04")
    assert_answer(_login(api, "soacha_centro", WRONG_PIN), 423, "J-05")
    assert_answer(_login(api, "soacha_centro", TEST_PINS["soacha_centro"]), 423, "J-05")


@step("A-06", "A-03")
def test_a06_malformed_pin_is_not_counted(api, services):
    attempts_before = services.stores.get_pin("danubio").failed_attempts
    assert_answer(_login(api, "danubio", "48a1"), 400, "J-06")
    assert services.stores.get_pin("danubio").failed_attempts == attempts_before


@step("A-07", "A-03")
def test_a07_unknown_store(api):
    assert_answer(_login(api, "bosa", TEST_PINS["danubio"]), 404, "J-07")


@step("A-08", "A-03")
def test_a08_san_mateo_with_yesterdays_pin(api):
    assert_answer(_login(api, "san_mateo", TEST_PINS["san_mateo"]), 401, "J-08")


@step("A-09", "A-03")
def test_a09_current_session(api):
    token = api.login("danubio")
    body = assert_answer(api.call("GET", "/api/sessions/current", token), 200, "J-09")
    assert body["store"]["id"] == "danubio"


@step("A-10", *[f"A-{number:02d}" for number in range(3, 10)])
def test_a10_missing_tampered_or_expired_token(api, services):
    assert_answer(api.call("GET", "/api/sessions/current"), 401, "J-10")
    payload, signature = api.login("danubio").split(".")
    tampered = f"{payload}.{signature[:-1]}{'A' if signature[-1] != 'A' else 'B'}"
    assert_answer(api.call("GET", "/api/sessions/current", tampered), 401, "J-11")
    assert_answer(api.call("GET", "/api/sessions/current", _expired_token(services)), 401, "J-12")


@step("A-11", *[f"A-{number:02d}" for number in range(3, 11)])
def test_a11_no_answer_shows_a_pin_or_its_hash(api):
    token = api.login("danubio")
    replies = [
        _login(api, "danubio", TEST_PINS["danubio"]),
        _login(api, "danubio", WRONG_PIN),
        _login(api, "danubio", "48a1"),
        _login(api, "bosa", TEST_PINS["danubio"]),
        _login(api, "san_mateo", TEST_PINS["san_mateo"]),
        api.call("GET", "/api/sessions/current", token),
        api.call("GET", "/api/sessions/current"),
    ]
    for reply in replies:
        assert "pbkdf2" not in reply.text
        for pin in TEST_PINS.values():
            assert pin not in reply.text


def _login(api, store_id: str, pin: str):
    return api.call("POST", "/api/sessions", json={"store_id": store_id, "pin": pin})


# Built with the real secret but a time already past, so only the expiry check can refuse it
def _expired_token(services) -> str:
    expired_at = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    claims = {"store_id": "danubio", "photo_set_ids": ["pestaninas"], "expires_at": expired_at}
    return create_token(claims, services.settings.token_secret)
