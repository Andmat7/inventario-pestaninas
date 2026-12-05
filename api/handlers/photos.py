"""Photo upload in two steps (signed form, then confirm), listing, the reason a slot has no photo, and removal"""
import secrets

from errors import InvalidRequest
from handlers.auth import require_session
from handlers.http import Request, iso_utc
from models.photo import MAX_PHOTO_BYTES, Photo, PhotoUpload, parse_photo_key, validate_photo_kind, validate_upload
from models.photo_skip import PhotoSkip
from storage.photo_bucket import UPLOAD_FORM_SECONDS, photo_url
from storage.services import Services


def create_upload_form(request: Request, services: Services) -> tuple[int, dict]:
    require_session(request, services)
    size_bytes = request.body.get("size_bytes")
    if not isinstance(size_bytes, int) or size_bytes < 1:
        raise InvalidRequest("Falta el tamaño de la foto («size_bytes»)")
    upload = PhotoUpload(request.text("product_id"), request.text("kind"), request.text("content_type"), size_bytes)
    services.products.get_product(upload.product_id)
    photo_key = upload.key_at(services.now(), secrets.token_hex(2))
    form = services.photo_bucket.create_upload_form(upload, photo_key)
    return 200, {"photo_key": photo_key, "upload": form, "expires_in_seconds": UPLOAD_FORM_SECONDS, "max_size_bytes": MAX_PHOTO_BYTES}


# S3 is asked for the real size and type, because the phone could upload something other than what it announced
def confirm_photo(request: Request, services: Services) -> tuple[int, dict]:
    claims = require_session(request, services)
    photo_key = request.text("photo_key")
    product_id, kind = parse_photo_key(photo_key)
    product = services.products.get_product(product_id)
    size_bytes, content_type = services.photo_bucket.photo_details(photo_key)
    validate_upload(content_type, size_bytes)
    photo = Photo(product_id, kind, photo_key, iso_utc(services.now()), claims["store_id"])
    services.photos.save_photo(photo, product.set_id)
    return 201, {"product_id": product_id, **photo.public_json(photo_url(photo_key))}


def list_product_photos(request: Request, services: Services) -> tuple[int, dict]:
    require_session(request, services)
    product = services.products.get_product(request.path_params["product_id"])
    photos = [photo.public_json(photo_url(photo.key)) for photo in services.photos.get_photos(product.id)]
    return 200, {"product_id": product.id, "photos": photos}


def skip_photo(request: Request, services: Services) -> tuple[int, dict]:
    claims = require_session(request, services)
    product = services.products.get_product(request.path_params["product_id"])
    skip = PhotoSkip(product.id, request.path_params["kind"], request.text("reason"), iso_utc(services.now()), claims["store_id"])
    services.photos.save_skip(skip, product.set_id)
    return 200, {"product_id": product.id, **skip.public_json()}


def delete_photo(request: Request, services: Services) -> tuple[int, None]:
    require_session(request, services)
    product = services.products.get_product(request.path_params["product_id"])
    services.photos.delete_photo(product.id, validate_photo_kind(request.path_params["kind"]))
    return 204, None
