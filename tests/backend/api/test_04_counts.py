"""A-25 to A-28: sending a store's daily count, sending it again, reading it, and the refusals"""
import pytest

from backend.api.answers import assert_answer
from cascade import step

pytestmark = pytest.mark.usefixtures("clean_data")
DAY = "2026-11-28"
COUNT_BODY = {
    "set_id": "pestaninas",
    "date": DAY,
    "counted_at": "2026-11-28T14:02:00Z",
    "items": [
        {"product_id": "DF0002", "labeled": 3, "unlabeled": 1},
        {"product_id": "DF0013", "labeled": 0, "unlabeled": 2},
    ],
}
DANUBIO_COUNT_PATH = f"/api/counts/danubio/pestaninas/{DAY}"


@step("A-25", "A-09")
def test_a25_send_the_count(api):
    token = api.login("danubio")
    body = assert_answer(api.call("POST", "/api/counts", token, json=COUNT_BODY), 201, "J-30")
    assert (body["counted_products"], body["total_units"], body["labels_to_print"]) == (2, 6, 3)


@step("A-26", "A-25")
def test_a26_sending_again_replaces_the_count(api):
    token = api.login("danubio")
    api.call("POST", "/api/counts", token, json=COUNT_BODY)
    second_version = {**COUNT_BODY, "items": [{"product_id": "DF0002", "labeled": 5, "unlabeled": 0}]}
    assert_answer(api.call("POST", "/api/counts", token, json=second_version), 201, "J-30")
    body = assert_answer(api.call("GET", DANUBIO_COUNT_PATH, token), 200, "J-31")
    assert body["items"] == [{"product_id": "DF0002", "labeled": 5, "unlabeled": 0, "expected": 0, "difference": 5}]


@step("A-27", "A-25")
def test_a27_another_store_cannot_read_the_count(api):
    api.call("POST", "/api/counts", api.login("danubio"), json=COUNT_BODY)
    token = api.login("soacha_parque")
    assert_answer(api.call("GET", DANUBIO_COUNT_PATH, token), 403, "J-16")


@step("A-28", "A-25")
def test_a28_invalid_count_and_a_day_never_sent(api):
    token = api.login("danubio")
    unknown_product = {**COUNT_BODY, "items": [{"product_id": "DF9999", "labeled": 1, "unlabeled": 0}]}
    negative_units = {**COUNT_BODY, "items": [{"product_id": "DF0002", "labeled": -1, "unlabeled": 0}]}
    assert_answer(api.call("POST", "/api/counts", token, json=unknown_product), 400, "J-27")
    assert_answer(api.call("POST", "/api/counts", token, json=negative_units), 400, "J-27")
    terreros_token = api.login("terreros")
    assert_answer(api.call("GET", f"/api/counts/terreros/pestaninas/{DAY}", terreros_token), 404, "J-26")
