"""Lambda entry point: matches the route, runs its handler and turns every ApiError into its JSON answer"""
import re

from errors import ApiError, RouteNotFound
from handlers import counts, health, photos, products, sessions
from handlers.http import Request, json_response
from settings import Settings
from storage.services import Services

ROUTES = [
    ("GET", "/api/health", health.show_health),
    ("GET", "/api/stores", health.list_stores),
    ("POST", "/api/sessions", sessions.create_session),
    ("GET", "/api/sessions/current", sessions.show_current_session),
    ("GET", "/api/product-sets/{set_id}", products.show_product_set),
    ("GET", "/api/products/lookup", products.lookup_products),
    ("POST", "/api/photos/upload-form", photos.create_upload_form),
    ("POST", "/api/photos", photos.confirm_photo),
    ("GET", "/api/products/{product_id}/photos", photos.list_product_photos),
    ("POST", "/api/products/{product_id}/photos/{kind}/skip", photos.skip_photo),
    ("DELETE", "/api/products/{product_id}/photos/{kind}", photos.delete_photo),
    ("POST", "/api/counts", counts.save_count),
    ("GET", "/api/counts/{store_id}/{set_id}/{date}", counts.show_count),
]
COMPILED_ROUTES = [(method, re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", path) + "$"), handler) for method, path, handler in ROUTES]

_services: Services | None = None


def lambda_handler(event: dict, context) -> dict:
    global _services
    _services = _services or Services(Settings.from_environment())
    try:
        return handle(Request.from_event(event), _services)
    except ApiError as error:
        return json_response(error.status, error.to_json())


def handle(request: Request, services: Services) -> dict:
    try:
        handler = _match_route(request)
        status, body = handler(request, services)
        return json_response(status, body)
    except ApiError as error:
        return json_response(error.status, error.to_json())


def _match_route(request: Request):
    for method, pattern, handler in COMPILED_ROUTES:
        match = pattern.match(request.path)
        if match and method == request.method:
            request.path_params = match.groupdict()
            return handler
    raise RouteNotFound()
