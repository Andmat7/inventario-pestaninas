"""D-11 to D-14: product photos in DynamoDB, one per product and kind"""
import pytest

from cascade import step
from errors import PhotoNotFound
from models.photo import Photo

pytestmark = pytest.mark.usefixtures("clean_data")

UPLOADED_AT = "2026-11-28T15:15:00+00:00"


def box_photo(product_id: str, key_suffix: str = "20261128T101500Z-3f9a") -> Photo:
    return Photo(product_id, "box", f"{product_id}/box/{key_suffix}.jpg", UPLOADED_AT, "danubio")


@step("D-11", "D-07")
def test_d11_save_and_read_photo(services):
    photo = box_photo("DF0002")
    services.photos.save_photo(photo, "pestaninas")
    assert services.photos.get_photos("DF0002") == [photo]


@step("D-12", "D-11")
def test_d12_same_kind_replaces_previous_photo(services):
    services.photos.save_photo(box_photo("DF0002", "20261128T120000Z"), "pestaninas")
    photos = services.photos.get_photos("DF0002")
    assert len(photos) == 1
    assert photos[0].key == "DF0002/box/20261128T120000Z.jpg"


@step("D-13", "D-11")
def test_d13_delete_photo_then_missing_is_not_found(services):
    services.photos.delete_photo("DF0002", "box")
    assert services.photos.get_photos("DF0002") == []
    with pytest.raises(PhotoNotFound):
        services.photos.delete_photo("DF0002", "box")


@step("D-14", "D-11")
def test_d14_set_photos_come_in_one_query(services, monkeypatch):
    product_ids = [product.id for product in services.products.list_products_of_set("pestaninas")]
    for product_id in product_ids:
        services.photos.save_photo(box_photo(product_id), "pestaninas")
    queries = []
    original_query = services.photos.photos.query
    monkeypatch.setattr(services.photos.photos, "query", lambda **options: queries.append(options) or original_query(**options))
    photos_by_product = services.photos.list_photos_of_set("pestaninas")
    assert len(queries) == 1
    assert sorted(photos_by_product) == sorted(product_ids)
    assert all(len(photos) == 1 for photos in photos_by_product.values())
