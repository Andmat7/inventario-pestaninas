"""D-07 to D-10: products, product sets, barcodes shared by several products and the order of a set's products"""
import pytest

from cascade import step
from errors import ProductNotFound, ProductSetNotFound
from models.product import Product, classify_code

pytestmark = pytest.mark.usefixtures("clean_data")


def find_by_code(services, code: str) -> list[str]:
    kind, value = classify_code(code)
    return [product.id for product in services.products.find_products(kind, value)]


@step("D-07")
def test_d07_get_product_by_internal_id(services):
    product = services.products.get_product("DF0002")
    assert product.brand == "Cyzone"
    assert product.barcodes == ("200118939",)
    with pytest.raises(ProductNotFound):
        services.products.get_product("DF9999")


@step("D-09")
def test_d09_get_product_set(services):
    assert services.products.get_product_set("pestaninas").name == "Pestañinas"
    with pytest.raises(ProductSetNotFound):
        services.products.get_product_set("labiales")


@step("D-10", "D-07")
def test_d10_set_products_sorted_by_brand_then_name(services):
    products = services.products.list_products_of_set("pestaninas")
    assert len(products) == 18
    sort_keys = [(product.brand, product.name) for product in products]
    assert sort_keys == sorted(sort_keys)


# Last on purpose: the extra product stays in the tables for the rest of this module and would change the D-10 count.
# Files run alphabetically, so test_photos (which needs D-07) runs after this module.
@step("D-08", "D-07")
def test_d08_barcode_returns_every_product_that_shares_it(services):
    assert find_by_code(services, "200118939") == ["DF0002"]
    services.products.save_product(Product("DF9001", "pestaninas", "Extra", "Cyzone", ("200118939",)))
    assert find_by_code(services, "200118939") == ["DF0002", "DF9001"]
    assert find_by_code(services, "999999999") == []
