"""Request read from an API Gateway (HTTP API v2) event, and the JSON response every handler returns"""
import base64
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

from errors import InvalidRequest

JSON_HEADERS = {"content-type": "application/json; charset=utf-8", "cache-control": "no-store"}


@dataclass
class Request:
    method: str
    path: str
    query: dict = field(default_factory=dict)
    headers: dict = field(default_factory=dict)
    body: dict = field(default_factory=dict)
    path_params: dict = field(default_factory=dict)

    @classmethod
    def from_event(cls, event: dict) -> "Request":
        http = event["requestContext"]["http"]
        headers = {name.lower(): value for name, value in (event.get("headers") or {}).items()}
        return cls(http["method"], event["rawPath"], event.get("queryStringParameters") or {}, headers, _read_body(event))

    def text(self, name: str) -> str:
        value = self.body.get(name)
        if not isinstance(value, str) or not value:
            raise InvalidRequest(f"Falta el campo «{name}»")
        return value


def json_response(status: int, body: dict | None = None) -> dict:
    if body is None:
        return {"statusCode": status, "headers": {"cache-control": "no-store"}, "body": ""}
    return {"statusCode": status, "headers": JSON_HEADERS, "body": json.dumps(body, ensure_ascii=False)}


def iso_utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_body(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    if not raw:
        return {}
    try:
        body = json.loads(raw)
    except json.JSONDecodeError as error:
        raise InvalidRequest("El cuerpo debe ser JSON") from error
    if not isinstance(body, dict):
        raise InvalidRequest("El cuerpo debe ser un objeto JSON")
    return body
