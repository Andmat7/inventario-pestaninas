"""U-15 to U-18 and U-22: photo kinds, upload limits, photo keys and the reasons a slot has no photo"""
from datetime import datetime, timezone

import pytest

from cascade import step
from errors import InvalidPhotoKey, InvalidPhotoKind, InvalidSkipReason, NotAnImage, PhotoTooLarge
from models.photo import MAX_PHOTO_BYTES, PhotoUpload, parse_photo_key, validate_photo_kind, validate_upload
from models.photo_skip import PhotoSkip

UPLOAD_TIME = datetime(2026, 11, 28, 10, 15, tzinfo=timezone.utc)


@step("U-15")
def test_u15_validate_photo_kind():
    for kind in ["wrapped", "unwrapped", "open", "barcode"]:
        assert validate_photo_kind(kind) == kind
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
    assert PhotoUpload("DF0002", "wrapped", "image/jpeg", 2000).key_at(UPLOAD_TIME, "3f9a") == "DF0002/wrapped/20261128T101500Z-3f9a.jpg"
    assert PhotoUpload("DF0002", "barcode", "image/png", 2000).key_at(UPLOAD_TIME, "0b1c") == "DF0002/barcode/20261128T101500Z-0b1c.png"


@step("U-18", "U-17")
def test_u18_parse_photo_key_refuses_foreign_keys():
    assert parse_photo_key("DF0002/wrapped/20261128T101500Z-3f9a.jpg") == ("DF0002", "wrapped")
    for foreign_key in ["../x.jpg", "DF0002/wrapped/../../secret.jpg", "DF0002/selfie/20261128T101500Z-3f9a.jpg", "DF0002/wrapped/20261128T101500Z-3f9a.jpg\n", ""]:
        with pytest.raises(InvalidPhotoKey):
            parse_photo_key(foreign_key)


@step("U-22", "U-15")
def test_u22_photo_skip_accepts_only_its_two_reasons():
    skip = PhotoSkip("DF0002", "barcode", "not_needed", "2026-11-28T10:15:00Z", "danubio")
    assert PhotoSkip.from_json(skip.to_json()) == skip
    assert PhotoSkip("DF0002", "open", "not_found", "2026-11-28T10:15:00Z", "danubio").reason == "not_found"
    with pytest.raises(InvalidSkipReason):
        PhotoSkip("DF0002", "barcode", "lazy", "2026-11-28T10:15:00Z", "danubio")
    with pytest.raises(InvalidPhotoKind):
        PhotoSkip("DF0002", "selfie", "not_needed", "2026-11-28T10:15:00Z", "danubio")
