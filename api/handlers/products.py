"""A product set with its photos, and the lookup used when a code is typed or scanned"""
from errors import InvalidRequest
from handlers.auth import require_session
from handlers.http import Request
from models.product import classify_code
from storage.photo_bucket import photo_url
from storage.services import Services


def show_product_set(request: Request, services: Services) -> tuple[int, dict]:
    require_session(request, services)
    product_set = services.products.get_product_set(request.path_params["set_id"])
    photos_by_product = services.photos.list_photos_of_set(product_set.id)
    products = [
        {**product.to_json(), "photos": [photo.public_json(photo_url(photo.key)) for photo in photos_by_product.get(product.id, [])]}
        for product in services.products.list_products_of_set(product_set.id)
    ]
    return 200, {**product_set.to_json(), "products": products}


def lookup_products(request: Request, services: Services) -> tuple[int, dict]:
    require_session(request, services)
    code = request.query.get("code", "")
    if not code:
        raise InvalidRequest("Falta el parámetro «code»")
    matched_by, value = classify_code(code)
    products = services.products.find_products(matched_by, value)
    found = [{"id": product.id, "name": product.name, "brand": product.brand} for product in products]
    return 200, {"code": code, "matched_by": matched_by, "products": found}
