"""Reads the session from the Authorization header; every route marked 🔒 in tests/README.md calls it first"""
from errors import MissingToken
from handlers.http import Request
from security.token import read_token
from storage.services import Services


def require_session(request: Request, services: Services) -> dict:
    """Answers the token claims: store_id, photo_set_ids and expires_at"""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise MissingToken()
    return read_token(token, services.settings.token_secret, services.now())
