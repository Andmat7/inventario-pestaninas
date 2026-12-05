"""A-12 and A-13: the product set of the store and the lookup of a typed or scanned code"""
import pytest

from backend.api.answers import assert_answer
from cascade import step

pytestmark = pytest.mark.usefixtures("clean_data")
PRODUCT_IDS = [f"DF{number:04d}" for number in range(1, 19)]


@step("A-12", "A-09")
def test_a12_product_set_has_18_products(api):
    token = api.login("danubio")
    body = assert_answer(api.call("GET", "/api/product-sets/pestaninas", token), 200, "J-13")
    assert sorted(product["id"] for product in body["products"]) == PRODUCT_IDS


@step("A-13", "A-09")
def test_a13_lookup_by_barcode_internal_id_and_unknown_code(api):
    token = api.login("danubio")
    cases = [
        ("00200117467", "barcode", ["DF0008"]),
        ("DF0001", "internal_id", ["DF0001"]),
        ("99999", "barcode", []),
    ]
    for code, matched_by, product_ids in cases:
        body = assert_answer(api.call("GET", "/api/products/lookup", token, params={"code": code}), 200, "J-14")
        assert body["matched_by"] == matched_by
        assert [product["id"] for product in body["products"]] == product_ids
