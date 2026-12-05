"""D-11 to D-15: product photos in DynamoDB, one per product and kind, or the reason that slot has none"""
import pytest

from cascade import step
from errors import PhotoNotFound
from models.photo import Photo
from models.photo_skip import PhotoSkip

pytestmark = pytest.mark.usefixtures("clean_data")

UPLOADED_AT = "2026-11-28T15:15:00+00:00"


def wrapped_photo(product_id: str, key_suffix: str = "20261128T101500Z-3f9a") -> Photo:
    return Photo(product_id, "wrapped", f"{product_id}/wrapped/{key_suffix}.jpg", UPLOADED_AT, "danubio")


@step("D-11", "D-07")
def test_d11_save_and_read_photo(services):
    photo = wrapped_photo("DF0002")
    services.photos.save_photo(photo, "pestaninas")
    assert services.photos.get_photos("DF0002") == [photo]


@step("D-12", "D-11")
def test_d12_same_kind_replaces_previous_photo(services):
    services.photos.save_photo(wrapped_photo("DF0002", "20261128T120000Z"), "pestaninas")
    photos = services.photos.get_photos("DF0002")
    assert len(photos) == 1
    assert photos[0].key == "DF0002/wrapped/20261128T120000Z.jpg"


@step("D-13", "D-11")
def test_d13_delete_photo_then_missing_is_not_found(services):
    services.photos.delete_photo("DF0002", "wrapped")
    assert services.photos.get_photos("DF0002") == []
    with pytest.raises(PhotoNotFound):
        services.photos.delete_photo("DF0002", "wrapped")


@step("D-14", "D-11")
def test_d14_set_photos_come_in_one_query(services, monkeypatch):
    product_ids = [product.id for product in services.products.list_products_of_set("pestaninas")]
    for product_id in product_ids:
        services.photos.save_photo(wrapped_photo(product_id), "pestaninas")
    queries = []
    original_query = services.photos.photos.query
    monkeypatch.setattr(services.photos.photos, "query", lambda **options: queries.append(options) or original_query(**options))
    slots_by_product = services.photos.list_slots_of_set("pestaninas")
    assert len(queries) == 1
    assert sorted(slots_by_product) == sorted(product_ids)
    assert all(len(slots) == 1 for slots in slots_by_product.values())


@step("D-15", "D-12", "D-13")
def test_d15_a_skip_and_a_photo_share_their_slot(services):
    skip = PhotoSkip("DF0002", "wrapped", "not_found", UPLOADED_AT, "danubio")
    services.photos.save_photo(wrapped_photo("DF0002"), "pestaninas")
    services.photos.save_skip(skip, "pestaninas")
    assert services.photos.get_photos("DF0002") == []
    assert services.photos.list_slots_of_set("pestaninas")["DF0002"] == [skip]
    services.photos.save_photo(wrapped_photo("DF0002"), "pestaninas")
    assert services.photos.list_slots_of_set("pestaninas")["DF0002"] == [wrapped_photo("DF0002")]
    services.photos.delete_photo("DF0002", "wrapped")
    assert "DF0002" not in services.photos.list_slots_of_set("pestaninas")
