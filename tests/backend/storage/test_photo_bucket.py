"""S-01 to S-05: signed upload forms, the object in the bucket and the public photo path"""
import base64
import json
from datetime import datetime, timezone

import pytest
import requests

from cascade import step
from errors import UploadNotFound
from models.photo import PhotoUpload
from storage.photo_bucket import photo_url

pytestmark = pytest.mark.usefixtures("clean_data")

MOMENT = datetime(2026, 11, 28, 10, 15, tzinfo=timezone.utc)
TWO_MEGABYTES = b"\xff\xd8" + b"0" * (2 * 1024 * 1024 - 2)
MAX_PHOTO_BYTES = 15 * 1024 * 1024


def upload_jpeg(services, moment: datetime, content: bytes = TWO_MEGABYTES) -> str:
    """Goes through the same signed form the phone uses, and answers the key of the new photo"""
    upload = PhotoUpload("DF0002", "wrapped", "image/jpeg", len(content))
    key = upload.key_at(moment, "3f9a")
    form = services.photo_bucket.create_upload_form(upload, key)
    reply = requests.post(form["url"], data=form["fields"], files={"file": ("photo.jpg", content, "image/jpeg")}, timeout=30)
    reply.raise_for_status()
    return key


def policy_conditions(form: dict) -> list:
    return json.loads(base64.b64decode(form["fields"]["policy"]))["conditions"]


@step("S-01")
def test_s01_upload_form_has_key_type_and_size_limit(services):
    upload = PhotoUpload("DF0002", "wrapped", "image/jpeg", len(TWO_MEGABYTES))
    form = services.photo_bucket.create_upload_form(upload, upload.key_at(MOMENT, "3f9a"))
    assert form["url"].endswith("/s3/difer-local-photos")
    assert form["fields"]["key"] == "photos/DF0002/wrapped/20261128T101500Z-3f9a.jpg"
    assert form["fields"]["Content-Type"] == "image/jpeg"
    assert ["content-length-range", 1, MAX_PHOTO_BYTES] in policy_conditions(form)


@step("S-02", "S-01")
def test_s02_two_megabyte_jpeg_uploads_with_the_form(services):
    upload_jpeg(services, MOMENT)


@step("S-03", "S-02")
def test_s03_photo_details_are_read_from_s3(services):
    key = upload_jpeg(services, MOMENT)
    assert services.photo_bucket.photo_details(key) == (len(TWO_MEGABYTES), "image/jpeg")
    with pytest.raises(UploadNotFound):
        services.photo_bucket.photo_details("DF0002/wrapped/20991231T000000Z.jpg")


@step("S-04")
def test_s04_photo_url_is_relative_to_the_site(services):
    assert photo_url("DF0002/wrapped/20261128T101500Z-3f9a.jpg") == "/photos/DF0002/wrapped/20261128T101500Z-3f9a.jpg"


@step("S-05", "S-02")
def test_s05_replacing_a_photo_keeps_the_original_object(services):
    first_key = upload_jpeg(services, MOMENT)
    second_key = upload_jpeg(services, datetime(2026, 11, 28, 10, 16, tzinfo=timezone.utc))
    assert second_key != first_key
    assert services.photo_bucket.photo_details(first_key) == (len(TWO_MEGABYTES), "image/jpeg")
    assert services.photo_bucket.photo_details(second_key) == (len(TWO_MEGABYTES), "image/jpeg")
