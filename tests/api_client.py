"""HTTP client for the local server, used by the API and flow tests"""
import requests

from local_environment import TEST_PINS


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def call(self, method: str, path: str, token: str = "", **options) -> requests.Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return requests.request(method, self.base_url + path, headers=headers, timeout=30, **options)

    def login(self, store_id: str) -> str:
        """Token of a store with its test PIN"""
        reply = self.call("POST", "/api/sessions", json={"store_id": store_id, "pin": TEST_PINS[store_id]})
        reply.raise_for_status()
        return reply.json()["token"]

    def upload_photo(self, token: str, product_id: str, kind: str, content: bytes = b"\xff\xd8photo") -> dict:
        """Full upload: signed form, file to the bucket, confirmation; answers the confirmation JSON"""
        form = self.call("POST", "/api/photos/upload-form", token, json={"product_id": product_id, "kind": kind, "content_type": "image/jpeg", "size_bytes": len(content)})
        form.raise_for_status()
        upload = form.json()["upload"]
        requests.post(upload["url"], data=upload["fields"], files={"file": ("photo.jpg", content, "image/jpeg")}, timeout=30).raise_for_status()
        confirmed = self.call("POST", "/api/photos", token, json={"photo_key": form.json()["photo_key"]})
        confirmed.raise_for_status()
        return confirmed.json()
