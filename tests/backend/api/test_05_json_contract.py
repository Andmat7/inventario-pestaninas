"""A-24: every JSON answer says it is UTF-8 JSON; runs last because it looks at answers of every test before it"""
import pytest

from cascade import step

pytestmark = pytest.mark.usefixtures("clean_data")
JSON_CONTENT_TYPE = "application/json; charset=utf-8"


@step("A-24", *[f"A-{number:02d}" for number in range(1, 24)])
def test_a24_json_answers_declare_utf8(api):
    token = api.login("danubio")
    replies = [
        api.call("GET", "/api/health"),
        api.call("GET", "/api/stores"),
        api.call("POST", "/api/sessions", json={"store_id": "bosa", "pin": "4821"}),
        api.call("GET", "/api/sessions/current"),
        api.call("GET", "/api/sessions/current", token),
        api.call("GET", "/api/product-sets/pestaninas", token),
    ]
    for reply in replies:
        assert reply.headers["content-type"] == JSON_CONTENT_TYPE
