"""Daily count sync from the phone, and reading it back; a store only reaches its own count"""
from errors import InvalidCount, NotYourStore
from handlers.auth import require_session
from handlers.http import Request, iso_utc
from models.count import Count, CountItem
from storage.services import Services


def save_count(request: Request, services: Services) -> tuple[int, dict]:
    claims = require_session(request, services)
    product_ids = _product_ids(request.text("set_id"), services)
    items = request.body.get("items")
    if not isinstance(items, list):
        raise InvalidCount("Faltan los productos contados («items»)")
    count_items = tuple(CountItem.from_json(item) for item in items)
    unknown_ids = {item.product_id for item in count_items} - set(product_ids)
    if unknown_ids:
        raise InvalidCount(f"Estos productos no son del conjunto: {', '.join(sorted(unknown_ids))}")
    count = Count(claims["store_id"], request.text("set_id"), request.text("date"), count_items, iso_utc(services.now()))
    services.counts.save_count(count)
    return 201, count.summary_json(len(product_ids))


def show_count(request: Request, services: Services) -> tuple[int, dict]:
    claims = require_session(request, services)
    store_id, set_id, date = (request.path_params[name] for name in ("store_id", "set_id", "date"))
    if store_id != claims["store_id"]:
        raise NotYourStore()
    count = services.counts.get_count(store_id, set_id, date)
    return 200, count.detail_json(_product_ids(set_id, services))


def _product_ids(set_id: str, services: Services) -> list[str]:
    services.products.get_product_set(set_id)
    return [product.id for product in services.products.list_products_of_set(set_id)]
