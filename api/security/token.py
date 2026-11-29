"""Session token: base64 JSON claims + HMAC-SHA256 signature; built with the standard library so the Lambda needs no packages"""
import base64
import hashlib
import hmac
import json
from datetime import datetime, timezone

from errors import InvalidToken, SessionExpired


def create_token(claims: dict, secret: str) -> str:
    """claims must carry store_id, photo_set_ids and expires_at (ISO 8601)"""
    payload = _encode(json.dumps(claims, separators=(",", ":")).encode())
    return f"{payload}.{_sign(payload, secret)}"


def read_token(token: str, secret: str, now: datetime) -> dict:
    payload, _, signature = str(token).partition(".")
    if not signature or not hmac.compare_digest(signature, _sign(payload, secret)):
        raise InvalidToken()
    claims = json.loads(_decode(payload))
    if now >= datetime.fromisoformat(claims["expires_at"]).astimezone(timezone.utc):
        raise SessionExpired()
    return claims


def _sign(payload: str, secret: str) -> str:
    return _encode(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())


def _encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
