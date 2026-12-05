"""U-01 to U-06: barcodes, internal ids and the catalog file"""
import json
from pathlib import Path

import pytest

from cascade import step
from errors import InvalidBarcode
from models.product import Product, classify_code, is_internal_id, next_internal_id, normalize_barcode

CATALOG_PATH = Path(__file__).resolve().parents[3] / "data" / "catalog.json"


@step("U-01")
def test_u01_normalize_barcode_drops_leading_zeros():
    assert normalize_barcode("00200117467") == "200117467"
    assert normalize_barcode("0014373") == "14373"
    assert normalize_barcode("200117467") == "200117467"


@step("U-02", "U-01")
def test_u02_normalize_barcode_refuses_empty_spaces_and_letters():
    for invalid_code in ["", " 123", "123 ", "12a3", "１２３", "123\n"]:
        with pytest.raises(InvalidBarcode):
            normalize_barcode(invalid_code)


@step("U-03")
def test_u03_is_internal_id():
    assert is_internal_id("DF0001")
    for other_code in ["P303", "200118939", "DF1", "df0001", "DF00012"]:
        assert not is_internal_id(other_code)


@step("U-04", "U-03")
def test_u04_next_internal_id():
    assert next_internal_id("DF0018") == "DF0019"
    assert next_internal_id("DF0099") == "DF0100"


@step("U-05", "U-01", "U-03")
def test_u05_classify_code():
    assert classify_code("DF0002") == ("internal_id", "DF0002")
    assert classify_code("df0002") == ("internal_id", "DF0002")
    assert classify_code("0014373") == ("barcode", "14373")
    assert classify_code("p1532") == ("legacy_code", "P1532")


@step("U-06", "U-01", "U-03")
def test_u06_catalog_ids_are_unique_and_barcodes_never_look_internal():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    products = [Product.from_json(product) for product in catalog["products"]]
    ids = [product.id for product in products]
    assert len(ids) == 18 and len(set(ids)) == 18
    assert all(is_internal_id(product_id) for product_id in ids)
    assert not any(barcode.startswith("DF") for product in products for barcode in product.barcodes)
    assert [product.id for product in products if not product.barcodes] == ["DF0001", "DF0006", "DF0013"]
