"""A-14 to A-23 and A-29: signed upload forms, confirmation, the photos of a product, their removal and the slots closed without a photo"""
import boto3
import pytest
import requests

from backend.api.answers import assert_answer
from cascade import step
from local_environment import PHOTO_BUCKET

pytestmark = pytest.mark.usefixtures("clean_data")
MB = 1024 * 1024
FORM_BODY = {"product_id": "DF0002", "kind": "wrapped", "content_type": "image/jpeg", "size_bytes": 2_340_000}


@step("A-14", "A-09")
def test_a14_danubio_asks_for_an_upload_form(api):
    token = api.login("danubio")
    body = assert_answer(api.call("POST", "/api/photos/upload-form", token, json=FORM_BODY), 200, "J-15")
    assert body["photo_key"].startswith("DF0002/wrapped/")


@step("A-15", "A-14")
def test_a15_soacha_parque_asks_for_an_upload_form(api):
    token = api.login("soacha_parque")
    assert_answer(api.call("POST", "/api/photos/upload-form", token, json=FORM_BODY), 200, "J-15")


@step("A-16", "A-14")
def test_a16_rejected_upload_forms(api):
    token = api.login("danubio")
    cases = [
        ({**FORM_BODY, "kind": "selfie"}, 400, "J-17"),
        ({**FORM_BODY, "content_type": "application/pdf"}, 400, "J-18"),
        ({**FORM_BODY, "size_bytes": 16 * MB}, 400, "J-19"),
        ({**FORM_BODY, "product_id": "DF9999"}, 404, "J-20"),
    ]
    for body, status, answer_id in cases:
        assert_answer(api.call("POST", "/api/photos/upload-form", token, json=body), status, answer_id)


@step("A-17", "A-14")
def test_a17_upload_then_confirm(api):
    token = api.login("danubio")
    body = assert_answer(upload_and_confirm(api, token, "DF0002", "wrapped"), 201, "J-21")
    assert body["uploaded_by"] == "danubio"


@step("A-18", "A-17")
def test_a18_confirm_a_photo_that_was_never_uploaded(api):
    token = api.login("danubio")
    reply = api.call("POST", "/api/photos", token, json={"photo_key": "DF0002/wrapped/20990101T000000Z-0000.jpg"})
    assert_answer(reply, 404, "J-22")


@step("A-19", "A-17")
def test_a19_confirm_a_manipulated_key(api):
    token = api.login("danubio")
    assert_answer(api.call("POST", "/api/photos", token, json={"photo_key": "../x.jpg"}), 400, "J-23")


@step("A-20", "A-17")
def test_a20_confirm_a_file_uploaded_past_the_form(api):
    token = api.login("danubio")
    photo_key = "DF0002/wrapped/20261128T101500Z-3f9a.jpg"
    boto3.client("s3").put_object(Bucket=PHOTO_BUCKET, Key=f"photos/{photo_key}", Body=bytes(16 * MB), ContentType="image/jpeg")
    assert_answer(api.call("POST", "/api/photos", token, json={"photo_key": photo_key}), 400, "J-19")


@step("A-21", "A-17")
def test_a21_list_the_photos_of_a_product(api):
    token = api.login("danubio")
    body = assert_answer(api.call("GET", "/api/products/DF0002/photos", token), 200, "J-24")
    assert [(photo["kind"], photo["uploaded_by"]) for photo in body["photos"]] == [("wrapped", "danubio")]


@step("A-22", "A-21")
def test_a22_another_store_replaces_the_wrapped_photo(api):
    token = api.login("soacha_parque")
    assert_answer(upload_and_confirm(api, token, "DF0002", "wrapped"), 201, "J-21")
    body = assert_answer(api.call("GET", "/api/products/DF0002/photos", token), 200, "J-24")
    assert [(photo["kind"], photo["uploaded_by"]) for photo in body["photos"]] == [("wrapped", "soacha_parque")]


@step("A-23", "A-21")
def test_a23_delete_a_photo_twice(api):
    token = api.login("danubio")
    first = api.call("DELETE", "/api/products/DF0002/photos/wrapped", token)
    assert first.status_code == 204
    assert first.text == ""
    assert_answer(api.call("DELETE", "/api/products/DF0002/photos/wrapped", token), 404, "J-25")


@step("A-29", "A-23")
def test_a29_mark_a_slot_without_photo_then_a_photo_replaces_it(api):
    token = api.login("danubio")
    skip_url = "/api/products/DF0002/photos/barcode/skip"
    body = assert_answer(api.call("POST", skip_url, token, json={"reason": "not_needed"}), 200, "J-28")
    assert (body["reason"], body["marked_by"]) == ("not_needed", "danubio")
    assert_answer(api.call("POST", skip_url, token, json={"reason": "lazy"}), 400, "J-29")
    assert_answer(api.call("POST", "/api/products/DF0002/photos/selfie/skip", token, json={"reason": "not_found"}), 400, "J-17")
    product = next(item for item in set_products(api, token) if item["id"] == "DF0002")
    assert [(skip["kind"], skip["reason"]) for skip in product["skips"]] == [("barcode", "not_needed")]

    assert_answer(upload_and_confirm(api, token, "DF0002", "barcode"), 201, "J-21")
    product = next(item for item in set_products(api, token) if item["id"] == "DF0002")
    assert product["skips"] == [] and [photo["kind"] for photo in product["photos"]] == ["barcode"]


def set_products(api, token: str) -> list[dict]:
    return assert_answer(api.call("GET", "/api/product-sets/pestaninas", token), 200, "J-13")["products"]


# The three steps of the phone: signed form, file to the bucket, then confirmation
def upload_and_confirm(api, token: str, product_id: str, kind: str):
    form_body = {**FORM_BODY, "product_id": product_id, "kind": kind}
    form = assert_answer(api.call("POST", "/api/photos/upload-form", token, json=form_body), 200, "J-15")
    upload = form["upload"]
    file_sent = {"file": ("photo.jpg", b"\xff\xd8photo", "image/jpeg")}
    requests.post(upload["url"], data=upload["fields"], files=file_sent, timeout=30).raise_for_status()
    return api.call("POST", "/api/photos", token, json={"photo_key": form["photo_key"]})
