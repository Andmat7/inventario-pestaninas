"""Open routes: health check and the store list shown before logging in"""
from handlers.http import Request
from storage.services import Services


def show_health(request: Request, services: Services) -> tuple[int, dict]:
    return 200, {"status": "ok", "stage": services.settings.stage}


def list_stores(request: Request, services: Services) -> tuple[int, dict]:
    return 200, {"stores": [store.to_json() for store in services.stores.list_stores()]}
