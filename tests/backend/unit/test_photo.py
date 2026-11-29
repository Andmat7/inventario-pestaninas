"""U-15 to U-18: photo kinds, upload limits and photo keys"""
from datetime import datetime, timezone

import pytest

from cascade import step
from errors import InvalidPhotoKey, InvalidPhotoKind, NotAnImage, PhotoTooLarge
from models.photo import MAX_PHOTO_BYTES, PhotoUpload, parse_photo_key, validate_photo_kind, validate_upload

UPLOAD_TIME = datetime(2026, 11, 28, 10, 15, tzinfo=timezone.utc)


@step("U-15")
def test_u15_validate_photo_kind():
    assert validate_photo_kind("box") == "box"
    assert validate_photo_kind("store") == "store"
    with pytest.raises(InvalidPhotoKind):
        validate_photo_kind("selfie")


@step("U-16")
def test_u16_validate_upload_type_and_size():
    for content_type in ["image/jpeg", "image/png", "image/webp", "image/heic"]:
        validate_upload(content_type, MAX_PHOTO_BYTES)
    with pytest.raises(NotAnImage):
        validate_upload("application/pdf", 1000)
    with pytest.raises(PhotoTooLarge) as too_large:
        validate_upload("image/jpeg", MAX_PHOTO_BYTES + 1)
    assert too_large.value.to_json()["max_size_bytes"] == 15 * 1024 * 1024


@step("U-17", "U-15")
def test_u17_photo_key_carries_product_kind_and_time():
    assert PhotoUpload("DF0002", "box", "image/jpeg", 2000).key_at(UPLOAD_TIME, "3f9a") == "DF0002/box/20261128T101500Z-3f9a.jpg"
    assert PhotoUpload("DF0002", "store", "image/png", 2000).key_at(UPLOAD_TIME, "0b1c") == "DF0002/store/20261128T101500Z-0b1c.png"


@step("U-18", "U-17")
def test_u18_parse_photo_key_refuses_foreign_keys():
    assert parse_photo_key("DF0002/box/20261128T101500Z-3f9a.jpg") == ("DF0002", "box")
    for foreign_key in ["../x.jpg", "DF0002/box/../../secret.jpg", "DF0002/selfie/20261128T101500Z-3f9a.jpg", "DF0002/box/20261128T101500Z-3f9a.jpg\n", ""]:
        with pytest.raises(InvalidPhotoKey):
            parse_photo_key(foreign_key)
